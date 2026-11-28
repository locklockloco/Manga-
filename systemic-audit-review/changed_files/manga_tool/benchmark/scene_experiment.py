"""Opt-in unreleased whole-composition experiment; default app is unchanged."""
import argparse
import hashlib
import json
import math
import os
import re
from pathlib import Path
import shutil
import tempfile
import time

import cv2
import numpy as np
from PIL import Image
from ..chapter import Chapter
from ..storage import resource_usage
from .dataset import atomic_json,file_hash,fingerprint,load_dataset,source_path,source_regions,valid_box
from .scene_layers import Mask,SceneModel,intersection
from .scene_cut_risk import technical_cut_risks
from .composition_graph import groups,consensus,native_composition,overlap,area,raster


def config_value(path):
    cfg=json.loads(Path(path).read_text())
    if cfg['schema']!='composition-graph-native-evidence-1' or cfg['mask_grid']!=4:raise ValueError('Unknown experiment/grid contract')
    if not 0<cfg['confidence']<1 or not 0<cfg['overlap']<.9 or not 0<cfg['match_iou']<=1 or not 0<cfg['match_containment']<=1:raise ValueError('Invalid inference configuration')
    if not cfg['view_width_ratios'] or any(not 1<=r<=10 for r in cfg['view_width_ratios']):raise ValueError('Invalid bounded analysis-view size')
    if not 1<=cfg['cpu_threads']<=8 or cfg['max_mask_cells']>32000000:raise ValueError('Invalid research resource budget')
    return cfg


def atomic_copy(source,destination):
    destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=destination.name+'.',suffix='.tmp',dir=destination.parent)
    try:
        with os.fdopen(fd,'wb') as out,Path(source).open('rb') as stream:shutil.copyfileobj(stream,out);out.flush();os.fsync(out.fileno())
        os.replace(tmp,destination)
    finally:Path(tmp).unlink(missing_ok=True)


def project_crop(reader,record,root):
    """Checksummed immutable raster + repairable public proposal; never approved."""
    root=Path(root);path=root/'proposals'/(record['id']+'.png');meta=root/'exports'/(record['id']+'.json');meta.parent.mkdir(exist_ok=True)
    identity={'bounds':record['bounds'],'source_regions':record['source_regions']}
    if record['metadata_only']:
        # Hide a stale public proposal only, preserving every immutable revision.
        path.unlink(missing_ok=True);return None
    saved=json.loads(meta.read_text()) if meta.exists() else None
    if saved and saved['identity']==identity:
        if not re.fullmatch(r'[0-9a-f]{64}',saved.get('sha256','')):raise ValueError('Invalid saved revision fingerprint')
        revision=root/'revisions'/(saved['sha256']+'.png')
        if revision.exists() and file_hash(revision)==saved['sha256']:
            if not path.exists() or file_hash(path)!=saved['sha256']:atomic_copy(revision,path)
            return {**saved,'projection':str(path.relative_to(root))}
        raise ValueError('Immutable research revision damaged/missing; original sources and valid history retained. Use a new experiment export folder.')
    root.joinpath('revisions').mkdir(exist_ok=True);temporary=root/'revisions'/(record['id']+'.pending.png')
    reader.save_png(record['bounds'],temporary);sha=file_hash(temporary);revision=root/'revisions'/(sha+'.png')
    try:
        if revision.exists():
            if file_hash(revision)!=sha:raise ValueError('Immutable revision content address is damaged')
        else:os.replace(temporary,revision)
    finally:temporary.unlink(missing_ok=True)
    saved={'identity':identity,'sha256':sha,'status':'UNVERIFIED_PROPOSAL','human_approved':False}
    atomic_json(meta,saved);atomic_copy(revision,path)
    return {**saved,'projection':str(path.relative_to(root))}


def control(root):
    path=Path(root)/'control.json'
    state=json.loads(path.read_text()).get('action','run') if path.exists() else 'run'
    if state not in {'run','pause','cancel'}:raise ValueError('Unknown experiment control action')
    return state


def coverage_tasks(reader,chapter,outputs,layers,cfg):
    """Source-local unknown-feature audit, never counted as artwork recall."""
    tasks=[];grid=cfg['mask_grid']
    for s in chapter['source_files']:
        roi=[0,s['y0'],s['width'],s['y1']]
        with reader.render(roi) as im:
            rgb=np.asarray(im.resize((math.ceil(im.width/grid),math.ceil(im.height/grid)),Image.Resampling.BOX).convert('RGB'))
        gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY);gx=cv2.Sobel(gray,cv2.CV_32F,1,0);gy=cv2.Sobel(gray,cv2.CV_32F,0,1)
        feature=(np.abs(gx)+np.abs(gy)>60);explained=np.zeros(feature.shape,bool);optional=np.zeros(feature.shape,bool)
        for p in outputs:
            if not overlap(p['bounds'],roi) or not p.get('scene_mask'):continue
            m=Mask.read(p['scene_mask']);a=raster(m,roi,grid)
            # The native raster can be larger than the coarse grid by <=3 pixels.
            small=cv2.resize(a.astype(np.uint8),(feature.shape[1],feature.shape[0]),interpolation=cv2.INTER_NEAREST)>0
            explained|=small
        for p in layers:
            if p['category']=='panel' or p['confidence']<cfg['optional_confidence'] or not overlap(p['model_box'],roi):continue
            a=raster(p['mask'],roi,grid);optional|=cv2.resize(a.astype(np.uint8),(feature.shape[1],feature.shape[0]),interpolation=cv2.INTER_NEAREST)>0
        unknown=feature&~explained&~optional
        count,labels,stats,_=cv2.connectedComponentsWithStats(cv2.dilate(unknown.astype(np.uint8),np.ones((5,5),np.uint8)),8)
        for n in range(1,count):
            x,y,w,h,_=map(int,stats[n]);pixels=int((unknown&(labels==n)).sum())
            if pixels<cfg['unexplained_min_cells']:continue
            b=[max(0,x*grid-16),max(0,s['y0']+y*grid-16),min(reader.width,(x+w)*grid+16),min(reader.height,s['y0']+(y+h)*grid+16)]
            tasks.append({'id':f'{chapter["chapter_id"]}_{s["source_id"]}_UNKNOWN_{n}','bounds':b,'source_regions':source_regions(chapter,b),'status':'needs_review','human_approved':False,'kind':'unclassified_visible_content','feature_cells':pixels,'reason':'Visible source structure outside predicted scene/optional layers. Could be missed drawing, lettering or noise; not verified missing artwork.'})
    return tasks


def run(dataset_path,destination,weights,config_path,chapters=None,export=True,model_factory=SceneModel):
    data=load_dataset(dataset_path,True);cfg=config_value(config_path);root=Path(destination).resolve()
    for c in data['chapters']:
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',c['chapter_id']):raise ValueError('Unsafe experiment chapter ID')
        for source in c.get('source_files',[]):
            if source_path(data,c['chapter_id'],source).resolve().is_relative_to(root):raise ValueError('Experiment output must not contain original sources')
    root.mkdir(parents=True,exist_ok=True)
    available={c['chapter_id'] for c in data['chapters'] if c.get('available') and c['split']=='development'}
    if chapters and set(chapters)-available:raise ValueError('Requested chapter unavailable or reserved as held-out; not processed by development runner')
    code={name:file_hash(Path(__file__).with_name(name)) for name in ['scene_experiment.py','scene_layers.py','composition_graph.py','scene_cut_risk.py','audit_seam_guard.py','dataset.py']}
    identity={'dataset_sha256':data['dataset_sha256'],'model_sha256':file_hash(weights),'config':cfg,'code':code,'opencv':cv2.__version__,'pillow':Image.__version__,'numpy':np.__version__,'chapters':sorted(chapters or available),'export':bool(export)}
    digest=fingerprint(identity);marker=root/'experiment.json'
    if marker.exists() and json.loads(marker.read_text())!={**identity,'run_sha256':digest}:raise ValueError('Changed chapter/input/source/settings/model/code; use a new experiment directory')
    if identity['model_sha256']!=cfg['model_sha256']:raise ValueError('Wrong model hash')
    atomic_json(marker,{**identity,'run_sha256':digest});start=time.monotonic();model=None;results=[];timings={'inference':0.,'association':0.,'native_analysis':0.,'coverage':0.,'export':0.};fresh=cached=0
    for c in data['chapters']:
        cid=c['chapter_id']
        if cid not in identity['chapters']:continue
        sources=[dict(s,id=s['source_id'],path=str(source_path(data,cid,s)),mode='RGB') for s in c['source_files']];reader=Chapter('/',sources)
        if reader.mixed_widths or any(s.get('discontinuity_before') for s in sources):
            results.append({'chapter_id':cid,'outputs':[],'status':'SOURCE_ALIGNMENT_REVIEW_REQUIRED','review_tasks':[{'bounds':[0,0,reader.width,reader.height],'source_regions':source_regions(c,[0,0,reader.width,reader.height]),'human_approved':False,'status':'needs_review','reason':'No invented alignment across different widths or known source gaps.'}]});continue
        observations=[];view_count=0
        for scale_index,ratio in enumerate(cfg['view_width_ratios']):
            height=round(reader.width*ratio/32)*32;step=round(height*(1-cfg['overlap'])/cfg['mask_grid'])*cfg['mask_grid']
            for y in range(0,reader.height,step):
                action=control(root)
                if action!='run':
                    atomic_json(root/'progress.json',{'phase':{'pause':'PAUSED','cancel':'CANCELLED'}[action],'completed_views':view_count,'run_sha256':digest,'human_approved':False});return {'status':{'pause':'PAUSED','cancel':'CANCELLED'}[action],'run_sha256':digest,'production_ready':False}
                box=[0,y,reader.width,min(reader.height,y+height)];vid=f'{cid}_L{scale_index}_Y{y:08d}';path=root/'windows'/(vid+'.json')
                if path.exists():
                    value=json.loads(path.read_text())
                    if value['run_sha256']!=digest or value['bounds']!=box or fingerprint(value['observations'])!=value['payload_sha256']:raise ValueError('Corrupt/mismatched window checkpoint')
                    found=[dict(p,mask=Mask.read(p['mask'])) for p in value['observations']];cached+=1
                else:
                    if model is None:model=model_factory(weights,cfg)
                    t=time.monotonic()
                    with reader.render(box) as im:found=model.predict(im,box,vid)
                    timings['inference']+=time.monotonic()-t;fresh+=1
                    records=[dict(p,mask=p['mask'].record()) for p in found];atomic_json(path,{'run_sha256':digest,'bounds':box,'source_regions':source_regions(c,box),'observations':records,'payload_sha256':fingerprint(records)})
                observations.extend(found);view_count+=1;atomic_json(root/'progress.json',{'phase':'INFERENCE','chapter_id':cid,'completed_views':view_count,'run_sha256':digest,'human_approved':False})
                if box[3]==reader.height:break
        t=time.monotonic();tracks,conflicts=groups(observations,cfg);timings['association']+=time.monotonic()-t;optional=[p for p in observations if p['category']!='panel'];outputs=[]
        for parts in tracks:
            uid=fingerprint(sorted(p['id'] for p in parts))[:12];anchor=[min(p['model_box'][0] for p in parts),min(p['model_box'][1] for p in parts),max(p['model_box'][2] for p in parts),max(p['model_box'][3] for p in parts)];flags=[];only=False
            try:core,union,votes=consensus(parts,cfg)
            except ValueError:
                core=union=None;votes={};only=True;flags.append('COMPOSITION_BUDGET_SOURCE_RANGE_REVIEW')
            t=time.monotonic();detail=native_composition(reader,core,optional,cfg,alternative=union) if core else {'bounds':anchor,'source_review_only':True,'flags':[],'evidence':{}}
            timings['native_analysis']+=time.monotonic()-t;bounds=detail['bounds'];only|=detail['source_review_only'];flags+=detail['flags']
            if not any(p['closed_vertical_context'] for p in parts):only=True;flags.append('NO_CLOSED_COMPOSITION_CONTEXT')
            ids={p['id'] for p in parts}
            if any(f['left'] in ids or f['right'] in ids for f in conflicts):only=True;flags.append('COMPETING_PARENT_CHILD_SCENES_KEEP_ALTERNATIVES')
            # A consensus may suppress a real disconnected detail. Never silently
            # treat its absence as proof of optional text or safe tightening.
            if union is not None:
                ext=[max(0,union.bounds[0]*4),max(0,union.bounds[1]*4),min(reader.width,union.bounds[2]*4),min(reader.height,union.bounds[3]*4)]
                if area(ext)>0 and overlap(ext,bounds)<area(ext)*.65:flags.append('SUBSTANTIAL_MODEL_MASK_DISAGREEMENT');only=True
            seam_risks=technical_cut_risks(data,c,bounds)
            if any(r['needs_review'] for r in seam_risks):only=True;flags.append('POSSIBLE_NATIVE_ART_CUT_AT_TECHNICAL_STRIP_SEAM')
            outputs.append({'id':cid+'_SCENE_'+uid,'bounds':bounds,'original_model_bounds':anchor,'source_regions':source_regions(c,bounds),'scene_mask':core.record() if core else None,'union_mask':union.record() if union else None,'mask_grid':cfg['mask_grid'],'view_members':sorted(ids),'independent_views':len(parts),'vote_evidence':votes,'technical_cut_risks':seam_risks,'native_evidence':detail['evidence'],'artwork_support_hypothesis':detail.get('native_support_hypothesis'),'flags':flags,'metadata_only':only,'status':'needs_review' if only else 'proposed','kind':'ambiguous' if only else 'artwork','human_approved':False,'drawing_completeness':'UNESTABLISHED'})
        outputs.sort(key=lambda p:(p['original_model_bounds'][1],-p['original_model_bounds'][0] if c.get('reading_direction')=='rtl' else p['original_model_bounds'][0]))
        t=time.monotonic();unknown=coverage_tasks(reader,c,outputs,observations,cfg);timings['coverage']+=time.monotonic()-t
        if export:
            t=time.monotonic()
            for p in outputs:
                if control(root)!='run':atomic_json(root/'progress.json',{'phase':'EXPORT_INTERRUPTED','run_sha256':digest});return {'status':'EXPORT_INTERRUPTED','production_ready':False}
                p['raster']=project_crop(reader,p,root)
            timings['export']+=time.monotonic()-t
        item={'chapter_id':cid,'source_count':len(sources),'views':view_count,'outputs':outputs,'layers':[dict(p,mask=p['mask'].record()) for p in observations],'conflicts':conflicts,'review_tasks':unknown,'status':'UNVERIFIED_RESEARCH','source_scope':c.get('acquisition'),'human_verified_instances':0}
        atomic_json(root/(cid+'.json'),item);results.append(item)
    # Rehash originals after computation as well as before any completed reuse.
    load_dataset(dataset_path,True)
    value={'schema_version':'composition-graph-native-evidence-1','dataset_sha256':data['dataset_sha256'],'run_sha256':digest,'chapters':results,'seconds':time.monotonic()-start,'stage_seconds':timings,'fresh_inference_views':fresh,'reused_views':cached,'resources':resource_usage(root),'actual_accuracy':None,'human_verified_references':0,'production_ready':False}
    atomic_json(root/'predictions.json',value);atomic_json(root/'progress.json',{'phase':'COMPLETE_UNVERIFIED','run_sha256':digest,'human_approved':False});return value


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('dataset',type=Path);parser.add_argument('-o','--output',type=Path,required=True);parser.add_argument('--weights',type=Path,required=True);parser.add_argument('--config',type=Path,required=True);parser.add_argument('--chapters',nargs='+');parser.add_argument('--no-export',action='store_true');args=parser.parse_args(argv)
    try:
        result=run(args.dataset,args.output,args.weights,args.config,args.chapters,not args.no_export)
        print(json.dumps({k:result.get(k) for k in ['seconds','stage_seconds','fresh_inference_views','reused_views','actual_accuracy','production_ready']},indent=2))
    except (OSError,ValueError,RuntimeError,cv2.error) as exc:parser.exit(1,f'Error: {exc}\n')


if __name__=='__main__':main()
