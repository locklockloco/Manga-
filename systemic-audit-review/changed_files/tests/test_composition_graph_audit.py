"""Engineering contracts, not verified manga accuracy references."""
import copy
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import pytest
from manga_tool.benchmark.scene_layers import Mask
from manga_tool.benchmark.composition_graph import groups,consensus,native_composition
from manga_tool.benchmark.scene_experiment import run,project_crop,atomic_copy
from manga_tool.benchmark.scene_evaluate import mask_iou,score_scene_trial
from manga_tool.benchmark.dataset import freeze_dataset,file_hash,source_regions,atomic_json
from manga_tool.chapter import Chapter

CONFIG=json.loads((Path(__file__).parents[1]/'benchmark_spec/composition_graph_config.json').read_text())


def observation(id,view,box,visible):
    return {'id':id,'view_id':view,'category':'panel','mask':Mask(box,np.ones((box[3]-box[1],box[2]-box[0]),bool)),'view_grid':visible,'view_box':[n*4 for n in visible],'model_box':[n*4 for n in box],'confidence':.9,'closed_vertical_context':True}


def test_chapter_masks_join_by_actual_shared_pixels_not_source_height():
    a=observation('a','v1',[3,90,90,160],[0,0,100,160]);b=observation('b','v2',[3,90,90,230],[0,80,100,240])
    tracks,conflicts=groups([a,b],CONFIG);assert len(tracks)==1 and not conflicts
    stable,union,_=consensus(tracks[0],CONFIG);assert union.bounds==[3,90,90,230] and stable.pixels==87*140


def test_distinct_panels_in_same_view_cannot_be_auto_fused():
    a=observation('whole','A',[0,0,100,200],[0,0,100,200]);b=observation('top','B',[0,0,100,100],[0,0,100,200]);c=observation('bottom','B',[0,100,100,200],[0,0,100,200])
    tracks,conflicts=groups([a,b,c],CONFIG);assert len(tracks)==2 and conflicts


def test_neighboring_color_similar_frames_do_not_join_without_shared_mask_pixels():
    a=observation('a','A',[0,0,100,50],[0,0,100,200]);b=observation('b','B',[0,60,100,120],[0,0,100,200])
    assert len(groups([a,b],CONFIG)[0])==2


def test_mask_disagreement_preserves_union_alternative_and_only_majority_in_core():
    a=observation('a','A',[0,0,100,100],[0,0,120,120]);b=observation('b','B',[0,0,90,100],[0,0,120,120])
    core,union,votes=consensus([a,b],CONFIG);assert core.bounds==[0,0,90,100] and union.bounds==[0,0,100,100] and votes['disagreement_cells']==1000


def test_mask_checkpoint_corruption_is_rejected_and_budget_is_bounded():
    mask=Mask([0,0,10,10],np.eye(10,dtype=bool));record=mask.record();assert np.array_equal(Mask.read(record).data,mask.data)
    record['sha256']='0'*64
    with pytest.raises(ValueError,match='Damaged'):Mask.read(record)
    cfg=dict(CONFIG,max_mask_cells=20)
    with pytest.raises(ValueError,match='budget'):consensus([observation('a','A',[0,0,10,10],[0,0,20,20])],cfg)


def reader_for(tmp_path,image):
    p=tmp_path/'source.png';image.save(p);s={'id':'S0001','source_id':'S0001','path':str(p),'order':1,'width':image.width,'height':image.height,'y0':0,'y1':image.height,'mode':'RGB','sha256':file_hash(p),'filename':p.name}
    return Chapter('/',[s]),s


def test_native_evidence_keeps_overflowing_helmet_full_background_and_both_characters(tmp_path):
    im=Image.new('RGB',(160,240),'white');d=ImageDraw.Draw(im);d.rectangle((20,70,140,210),fill='#909080');d.rectangle((50,45,80,110),fill='#314173');d.ellipse((90,120,120,155),fill='#daaa60');d.rectangle((23,150,30,190),fill='black')
    reader,s=reader_for(tmp_path,im);mask=Mask([5,18,36,53],np.ones((35,31),bool));result=native_composition(reader,mask,[],CONFIG)
    b=result['bounds'];assert b[0]<=20 and b[1]<=45 and b[2]>140 and b[3]>210
    assert 'NATIVE_PAINT_EXTENDS_PREDICTED_FRAME' in result['flags']
    assert file_hash(s['path'])==s['sha256']


def test_external_bubble_does_not_expand_artwork_but_embedded_pixels_are_untouched(tmp_path):
    im=Image.new('RGB',(240,240),'white');d=ImageDraw.Draw(im);d.rectangle((100,40,220,210),fill='#415a70');d.ellipse((5,35,140,90),fill='white',outline='black',width=3);d.text((20,45),'TEXT',fill='black')
    reader,_=reader_for(tmp_path,im);mask=Mask([0,9,56,53],np.ones((44,56),bool));bubble=Mask([0,8,36,24],np.ones((16,36),bool))
    p=native_composition(reader,mask,[{'category':'bubble','confidence':.95,'model_box':[0,32,144,96],'mask':bubble}],CONFIG)
    assert p['bounds'][0]>=90 and p['bounds'][1]<=40 and p['bounds'][2]>220 and p['bounds'][3]>210
    output=tmp_path/'crop.png';reader.save_png(p['bounds'],output)
    with Image.open(output) as saved:assert np.array_equal(np.asarray(saved),np.asarray(im.crop(p['bounds'])))


def test_standalone_text_even_with_false_panel_mask_is_metadata_only(tmp_path):
    im=Image.new('RGB',(160,200),'white');ImageDraw.Draw(im).text((20,50),'TEXT ONLY',fill='black',font_size=25)
    reader,_=reader_for(tmp_path,im);mask=Mask([0,0,40,50],np.ones((50,40),bool))
    result=native_composition(reader,mask,[{'category':'text','confidence':.95,'model_box':[0,0,160,200],'mask':mask}],CONFIG)
    assert result['source_review_only'] and 'INSUFFICIENT_NONOPTIONAL_ILLUSTRATION_EVIDENCE' in result['flags']


def corpus(tmp_path,chapters=1):
    records=[]
    for i in range(chapters):
        folder=tmp_path/f'input{i}';folder.mkdir();im=Image.new('RGB',(160,320),'white');ImageDraw.Draw(im).rectangle((20,30,140,290),fill=['#314173','#503121'][i%2]);reader,s=reader_for(folder,im)
        records.append({'chapter_id':f'C{i}','split':'development','available':True,'image_width':160,'image_height':320,'source_files':[s],'acquisition':'SYNTHETIC_ENGINEERING_ONLY','exhaustively_labeled':False})
    path=tmp_path/'dataset.json';d=freeze_dataset(path,records,[],{'synthetic_test':True});weights=tmp_path/'fake.onnx';weights.write_bytes(b'fake-model');cfg=dict(CONFIG,model_sha256=file_hash(weights));config=tmp_path/'config.json';atomic_json(config,cfg)
    return path,d,weights,config


class FakeModel:
    calls=[]
    def __init__(self,*args):pass
    def predict(self,image,box,view_id):
        self.calls.append(view_id);g=[box[0]//4,box[1]//4,math_ceil(box[2]/4),math_ceil(box[3]/4)];b=[5,max(8,g[1]),36,min(73,g[3])]
        if b[1]>=b[3]:return []
        o=observation(view_id+'_panel',view_id,b,g);return [o]


def math_ceil(x):
    import math
    return math.ceil(x)


def test_multiple_chapters_have_distinct_source_maps_and_restart_without_inference(tmp_path):
    ds,d,w,c=corpus(tmp_path,2);FakeModel.calls=[];root=tmp_path/'run';first=run(ds,root,w,c,model_factory=FakeModel)
    assert len(first['chapters'])==2 and all(p['human_approved'] is False for ch in first['chapters'] for p in ch['outputs'])
    def forbidden(*a):raise AssertionError('CNN must not be constructed on completed restart')
    second=run(ds,root,w,c,model_factory=forbidden);assert second['fresh_inference_views']==0 and second['reused_views']==first['fresh_inference_views']
    assert first['chapters']==second['chapters']
    hashes=[ch['outputs'][0]['source_regions'][0]['sha256'] for ch in second['chapters']];assert len(set(hashes))==2


def test_completed_trial_rejects_changed_settings_chapter_model_source_and_checkpoint(tmp_path):
    ds,d,w,c=corpus(tmp_path);root=tmp_path/'run';run(ds,root,w,c,model_factory=FakeModel)
    with pytest.raises(ValueError,match='Changed'):run(ds,root,w,c,chapters=['C0'],export=False,model_factory=FakeModel)
    cfg=json.loads(c.read_text());cfg['crop_padding']=2;atomic_json(c,cfg)
    with pytest.raises(ValueError,match='Changed'):run(ds,root,w,c,model_factory=FakeModel)
    cfg['crop_padding']=CONFIG['crop_padding'];atomic_json(c,cfg)
    with pytest.raises(ValueError,match='unavailable'):run(ds,root,w,c,chapters=['C1'],model_factory=FakeModel)
    window=next((root/'windows').glob('*.json'));value=json.loads(window.read_text());value['payload_sha256']='bad';atomic_json(window,value)
    with pytest.raises(ValueError,match='checkpoint'):run(ds,root,w,c,model_factory=FakeModel)
    Image.new('RGB',(160,320),'red').save(d['chapters'][0]['source_files'][0]['path'])
    with pytest.raises(ValueError,match='fingerprint'):run(ds,root,w,c,model_factory=FakeModel)


def test_pause_resume_cancel_and_inference_crash_keep_completed_views(tmp_path):
    ds,d,w,c=corpus(tmp_path);root=tmp_path/'run';root.mkdir();atomic_json(root/'control.json',{'action':'pause'})
    assert run(ds,root,w,c,model_factory=FakeModel)['status']=='PAUSED'
    atomic_json(root/'control.json',{'action':'cancel'});assert run(ds,root,w,c,model_factory=FakeModel)['status']=='CANCELLED'
    atomic_json(root/'control.json',{'action':'run'});FakeModel.calls=[]
    class Broken(FakeModel):
        def predict(self,*args):
            if len(FakeModel.calls)==1:raise RuntimeError('simulated crash')
            return super().predict(*args)
    with pytest.raises(RuntimeError,match='crash'):run(ds,root,w,c,model_factory=Broken)
    assert len(list((root/'windows').glob('*.json')))==1
    result=run(ds,root,w,c,model_factory=FakeModel);assert result['reused_views']==1


@pytest.mark.parametrize('damage',['corrupt','truncate','missing','replaced'])
def test_actual_projection_hash_repairs_from_valid_immutable_revision(tmp_path,damage):
    ds,d,w,c=corpus(tmp_path);chapter=d['chapters'][0];reader=Chapter('/',chapter['source_files']);root=tmp_path/'run';root.mkdir()
    p={'id':'C0_SCENE_TEST','bounds':[20,30,141,291],'source_regions':source_regions(chapter,[20,30,141,291]),'metadata_only':False}
    saved=project_crop(reader,p,root);path=root/saved['projection'];original=path.read_bytes()
    if damage=='missing':path.unlink()
    elif damage=='truncate':path.write_bytes(original[:35])
    elif damage=='replaced':Image.new('RGB',(20,20),'red').save(path)
    else:path.write_bytes(b'not PNG')
    assert project_crop(reader,p,root)['sha256']==saved['sha256'] and path.read_bytes()==original
    p['metadata_only']=True;project_crop(reader,p,root);assert not path.exists() and (root/'revisions'/(saved['sha256']+'.png')).exists()
    p['metadata_only']=False;project_crop(reader,p,root);assert path.read_bytes()==original


def test_interrupted_atomic_projection_copy_preserves_existing_valid_file(tmp_path,monkeypatch):
    import manga_tool.benchmark.scene_experiment as module
    source=tmp_path/'source';source.write_bytes(b'new');target=tmp_path/'target';target.write_bytes(b'valid-old')
    def crash(*a):raise OSError('simulated interrupted replacement')
    monkeypatch.setattr(module.os,'replace',crash)
    with pytest.raises(OSError):atomic_copy(source,target)
    assert target.read_bytes()==b'valid-old' and not list(tmp_path.glob('*.tmp'))


def test_no_labels_no_quality_score_no_inferred_approval(tmp_path):
    ds,d,w,c=corpus(tmp_path);p=run(ds,tmp_path/'run',w,c,model_factory=FakeModel);gold={'dataset_sha256':d['dataset_sha256'],'chapters':[]};value=score_scene_trial(d,gold,p)
    assert value['chapters'][0]['artwork_recall'] is None and value['mean_artwork_mask_iou'] is None and value['release_gate']['status']=='BLOCKED'
    p['chapters'][0]['outputs'][0]['human_approved']=True
    with pytest.raises(ValueError,match='approve'):score_scene_trial(d,gold,p)


def test_mask_overlap_is_only_scored_against_explicit_artwork_polygons():
    reference={'bounds':[0,0,8,8],'layers':[{'kind':'artwork','polygon':[[0,0],[7,0],[7,7],[0,7]]}]};whole=Mask([0,0,2,2],np.ones((2,2),bool));half=Mask([0,0,1,2],np.ones((2,1),bool))
    assert mask_iou(reference,whole,4)['iou']==1 and mask_iou(reference,half,4)['iou']==.5
    assert mask_iou({'bounds':[0,0,8,8],'layers':[]},whole,4) is None


def test_original_sources_cannot_be_inside_experiment_export_directory(tmp_path):
    ds,d,w,c=corpus(tmp_path)
    with pytest.raises(ValueError,match='original sources'):run(ds,tmp_path,w,c,model_factory=FakeModel)


def test_unavailable_or_holdout_chapter_is_not_used_as_development_evidence(tmp_path):
    ds,d,w,c=corpus(tmp_path)
    with pytest.raises(ValueError,match='unavailable'):run(ds,tmp_path/'run',w,c,chapters=['CH05_MISSING'],model_factory=FakeModel)


def test_saved_native_mask_cells_are_hypotheses_not_an_approval(tmp_path):
    im=Image.new('RGB',(160,200),'white');ImageDraw.Draw(im).rectangle((20,40,140,160),fill='#646480');reader,_=reader_for(tmp_path,im)
    scene=Mask([5,10,36,41],np.ones((31,31),bool));result=native_composition(reader,scene,[],CONFIG);stored=Mask.read(result['native_support_hypothesis'])
    assert stored.pixels>0 and result['evidence']['semantic_completeness']=='UNESTABLISHED'


def test_crash_after_revision_commit_recovers_projection_without_losing_history(tmp_path,monkeypatch):
    import manga_tool.benchmark.scene_experiment as module
    ds,d,w,c=corpus(tmp_path);chapter=d['chapters'][0];reader=Chapter('/',chapter['source_files']);root=tmp_path/'run';root.mkdir();bounds=[20,30,141,291]
    record={'id':'C0_SCENE_CRASH','bounds':bounds,'source_regions':source_regions(chapter,bounds),'metadata_only':False}
    original_copy=module.atomic_copy
    def crash(*args):raise OSError('simulated projection crash after immutable commit')
    monkeypatch.setattr(module,'atomic_copy',crash)
    with pytest.raises(OSError):project_crop(reader,record,root)
    revisions=list((root/'revisions').glob('*.png'));assert len(revisions)==1 and (root/'exports/C0_SCENE_CRASH.json').exists()
    sha=file_hash(revisions[0]);monkeypatch.setattr(module,'atomic_copy',original_copy)
    result=project_crop(reader,record,root)
    assert file_hash(root/result['projection'])==sha and file_hash(revisions[0])==sha
    assert file_hash(chapter['source_files'][0]['path'])==chapter['source_files'][0]['sha256']


def test_numpy_dependency_change_rejects_a_completed_inference_checkpoint(tmp_path,monkeypatch):
    import manga_tool.benchmark.scene_experiment as module
    ds,d,w,c=corpus(tmp_path);root=tmp_path/'run';run(ds,root,w,c,model_factory=FakeModel)
    monkeypatch.setattr(module.np,'__version__','changed-test-version')
    with pytest.raises(ValueError,match='Changed'):run(ds,root,w,c,model_factory=FakeModel)


def test_internal_seams_are_not_cuts_and_narrow_cut_is_unknown_not_positive(tmp_path):
    from manga_tool.benchmark.scene_cut_risk import technical_cut_risks
    ds,d,w,c=corpus(tmp_path);chapter=copy.deepcopy(d['chapters'][0]);source=chapter['source_files'][0];second=dict(source,source_id='S0002',id='S0002',order=2,y0=320,y1=640);chapter['source_files'].append(second);chapter['image_height']=640
    assert technical_cut_risks(d,chapter,[20,200,140,400])==[]
    risks=technical_cut_risks(d,chapter,[0,320,30,400]);assert risks[0]['needs_review'] is True and risks[0]['possible_illustration_across_strip_seam'] is None
