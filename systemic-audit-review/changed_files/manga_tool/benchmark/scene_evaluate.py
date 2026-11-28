"""Only explicit human artwork polygons can establish semantic mask agreement."""
import numpy as np
from PIL import Image,ImageDraw
from .scene_layers import Mask
from .score import evaluate


def mask_iou(reference,mask,grid):
    polygons=[p['polygon'] for p in reference.get('layers',[]) if p['kind']=='artwork']
    if not polygons:return None
    b=reference['bounds'];p=[v*grid for v in mask.bounds];box=[min(b[0],p[0]),min(b[1],p[1]),max(b[2],p[2]),max(b[3],p[3])]
    if box[2]-box[0]>20000:raise ValueError('Reference exceeds evaluation tile width budget')
    xs=np.arange(box[0],box[2])//grid-mask.bounds[0];vx=(xs>=0)&(xs<mask.data.shape[1]);inter=union=required=0
    for y in range(box[1],box[3],256):
        end=min(y+256,box[3]);gold=Image.new('1',(box[2]-box[0],end-y));draw=ImageDraw.Draw(gold)
        for poly in polygons:draw.polygon([(x-box[0],yy-y) for x,yy in poly],fill=1)
        ys=np.arange(y,end)//grid-mask.bounds[1];vy=(ys>=0)&(ys<mask.data.shape[0]);pred=np.zeros((end-y,box[2]-box[0]),bool)
        if vx.any() and vy.any():pred[np.ix_(vy,vx)]=mask.data[np.ix_(ys[vy],xs[vx])]
        a=np.asarray(gold,bool);inter+=int((a&pred).sum());union+=int((a|pred).sum());required+=int(a.sum())
    return {'iou':inter/union if union else None,'reference_retention':inter/required if required else None,'native_grid_step':grid,'reference_pixels':required,'intersection_pixels':inter,'scope':'Human artwork polygons vs predicted native-support hypothesis, not approval.'}


def score_scene_trial(dataset,gold,prediction):
    converted={'dataset_sha256':prediction['dataset_sha256'],'chapters':[]}
    for c in prediction['chapters']:
        out=[]
        for p in c['outputs']:
            if p.get('human_approved'):raise ValueError('Inferred composition cannot approve itself')
            for name in ['scene_mask','union_mask','artwork_support_hypothesis']:
                if p.get(name):Mask.read(p[name])
            # Existing scorer's exported channel is a hypothetical geometry
            # comparison only. All real files remain UNVERIFIED proposals.
            out.append({**p,'status':'needs_review' if p['metadata_only'] else 'exported'})
        converted['chapters'].append({'chapter_id':c['chapter_id'],'outputs':out,'review_tasks':c.get('review_tasks',[])})
    result=evaluate(dataset,gold,converted);masks=[]
    for c in gold.get('chapters',[]):
        scores=next((p for p in result['chapters'] if p['chapter_id']==c['chapter_id']),{})
        predictions=next((p for p in prediction['chapters'] if p['chapter_id']==c['chapter_id']),{'outputs':[]})
        matches={i['artwork_id']:i for i in scores.get('instances',[])}
        for a in c.get('annotations',[]):
            if a.get('verified') is not True or a.get('kind')!='artwork':continue
            ids=matches.get(a['id'],{}).get('matching_crop_ids',[])
            if len(ids)!=1:continue
            p=next(p for p in predictions['outputs'] if p['id']==ids[0])
            if not p.get('artwork_support_hypothesis'):continue
            metric=mask_iou(a,Mask.read(p['artwork_support_hypothesis']),p['mask_grid'])
            if metric is not None:masks.append({'chapter_id':c['chapter_id'],'artwork_id':a['id'],'proposal_id':p['id'],**metric})
    result.update(mask_comparisons=masks,mean_artwork_mask_iou=sum(m['iou'] for m in masks)/len(masks) if masks else None,
                  evaluation_scope='Unverified hypothesis geometry and explicit human reference masks only; not application artwork approval.')
    result['release_gate']['status']='BLOCKED'
    return result
