"""Chapter-wide composition hypotheses plus independent native-pixel evidence.

No face/person targeting, assumed 1280px artwork boundaries, generative pixels,
optional-text box expansion, or automatic human approval. Native evidence is a
fallible aid; frame masks do not establish complete illustrated compositions.
"""
import math
import cv2
import numpy as np
from .scene_layers import Mask,compact,intersection


def area(box):return max(0,box[2]-box[0])*max(0,box[3]-box[1])


def overlap(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))


def groups(observations,cfg):
    panels=[o for o in observations if o['category']=='panel'];parent=list(range(len(panels)));members={i:{i} for i in parent};edges=[];conflicts=[]
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,a in enumerate(panels):
        for j in range(i+1,len(panels)):
            b=panels[j]
            if a['view_id']==b['view_id'] or not overlap(a['view_box'],b['view_box']):continue
            common=[max(a['view_grid'][0],b['view_grid'][0]),max(a['view_grid'][1],b['view_grid'][1]),min(a['view_grid'][2],b['view_grid'][2]),min(a['view_grid'][3],b['view_grid'][3])]
            aa,bb=a['mask'].crop(common),b['mask'].crop(common)
            if aa is None or bb is None:continue
            n=intersection(aa,bb)
            if n<cfg['minimum_shared_cells']:continue
            iou=n/(aa.pixels+bb.pixels-n);contain=n/min(aa.pixels,bb.pixels)
            if iou>=cfg['match_iou'] and contain>=cfg['match_containment']:edges.append((iou,contain,i,j))
    for iou,contain,i,j in sorted(edges,reverse=True):
        a,b=root(i),root(j)
        if a==b:continue
        if {panels[k]['view_id'] for k in members[a]}&{panels[k]['view_id'] for k in members[b]}:
            conflicts.append({'left':panels[i]['id'],'right':panels[j]['id'],'reason':'distinct_scene_instances_coexist_in_same_view'});continue
        parent[b]=a;members[a]|=members.pop(b)
    return [[panels[k] for k in sorted(ids)] for ids in members.values()],conflicts


def consensus(parts,cfg):
    box=[min(p['mask'].bounds[0] for p in parts),min(p['mask'].bounds[1] for p in parts),max(p['mask'].bounds[2] for p in parts),max(p['mask'].bounds[3] for p in parts)]
    if area(box)>cfg['max_mask_cells']:raise ValueError('Composition mask exceeds research memory budget; retain ordered source-range task')
    shape=(box[3]-box[1],box[2]-box[0]);votes=np.zeros(shape,np.uint16);visible=np.zeros(shape,np.uint16)
    for p in parts:
        m=p['mask'];x,y,xx,yy=m.bounds;votes[y-box[1]:yy-box[1],x-box[0]:xx-box[0]]+=m.data
        a,b,c,d=max(box[0],p['view_grid'][0]),max(box[1],p['view_grid'][1]),min(box[2],p['view_grid'][2]),min(box[3],p['view_grid'][3])
        visible[b-box[1]:d-box[1],a-box[0]:c-box[0]]+=1
    # Each view votes only within its real field of view; missing rows are not zero evidence.
    required=np.maximum(1,visible//2+1);stable=(votes>=required)&(votes>0)
    core=compact(stable,box[:2]);union=compact(votes>0,box[:2])
    return core,union,{'union_cells':union.pixels,'stable_cells':core.pixels,'disagreement_cells':union.pixels-core.pixels}


def raster(mask,roi,grid):
    """Nearest-cell diagnostic only. Original image pixels are never resampled."""
    xs=np.arange(roi[0],roi[2])//grid-mask.bounds[0];ys=np.arange(roi[1],roi[3])//grid-mask.bounds[1]
    vx=(xs>=0)&(xs<mask.data.shape[1]);vy=(ys>=0)&(ys<mask.data.shape[0]);out=np.zeros((roi[3]-roi[1],roi[2]-roi[0]),bool)
    if vx.any() and vy.any():out[np.ix_(vy,vx)]=mask.data[np.ix_(ys[vy],xs[vx])]
    return out


def native_composition(reader,scene,optional,cfg,alternative=None):
    """All connected illustration support, not just the largest/face component.

    Optional masks affect geometry evidence, not the saved RGB. Disconnected
    components seeded anywhere in the scene remain part of the composition.
    A large change, open continuation or scene conflict is withheld for review.
    """
    grid=cfg['mask_grid'];pad=cfg['crop_padding'];b=[max(0,scene.bounds[0]*grid),max(0,scene.bounds[1]*grid),min(reader.width,scene.bounds[2]*grid),min(reader.height,scene.bounds[3]*grid)]
    margin=cfg['native_context_margin'];roi=[max(0,b[0]-margin),max(0,b[1]-margin),min(reader.width,b[2]+margin),min(reader.height,b[3]+margin)]
    if area(roi)>12000000:return {'bounds':b,'source_review_only':True,'flags':['NATIVE_ANALYSIS_BUDGET_SOURCE_REVIEW'],'evidence':{}}
    with reader.render(roi) as im:rgb=np.asarray(im.convert('RGB'))
    original=raster(scene,roi,grid);negative=np.zeros(original.shape,bool)
    for p in optional:
        if p['confidence']>=cfg['optional_confidence'] and overlap([v*grid for v in p['mask'].bounds],roi):negative|=raster(p['mask'],roi,grid)
    border=np.concatenate((rgb[:4].reshape(-1,3),rgb[-4:].reshape(-1,3),rgb[:,:4].reshape(-1,3),rgb[:,-4:].reshape(-1,3)))
    quant=border//16;colors,counts=np.unique(quant,axis=0,return_counts=True);canvas=colors[counts.argmax()]*16+8
    foreground=np.max(np.abs(rgb.astype(np.int16)-canvas),axis=2)>cfg['canvas_color_tolerance']
    # Retain non-optional native painting connected to ANY seed in the scene.
    # Exclusion is geometric only; no pixels are ever painted or made transparent.
    feature=foreground&~negative;radius=cfg['native_component_link_radius'];kernel=np.ones((radius*2+1,radius*2+1),np.uint8)
    linked=cv2.dilate(feature.astype(np.uint8),kernel);count,labels,stats,_=cv2.connectedComponentsWithStats(linked,8)
    primary=np.unique(labels[feature&original]);primary=primary[primary>0]
    disputed=raster(alternative,roi,grid) if alternative is not None else original
    seeded=np.unique(labels[feature&(original|disputed)]);seeded=seeded[seeded>0];keep=np.isin(labels,seeded)&feature
    extra_components=set(map(int,seeded))-set(map(int,primary))
    points=np.argwhere(keep);flags=['UNVERIFIED_COMPLETE_COMPOSITION','NATIVE_SUPPORT_IS_NOT_SEMANTIC_GOLD'];metadata=False
    if extra_components:
        metadata=True;flags.append('DISPUTED_NONOPTIONAL_COMPONENT_RETAINED_FOR_REVIEW')
    if len(points)<cfg['minimum_scene_pixels']:
        return {'bounds':b,'source_review_only':True,'flags':flags+['INSUFFICIENT_NONOPTIONAL_ILLUSTRATION_EVIDENCE'],'evidence':{'native_support_pixels':len(points)}}
    y,x=points.min(axis=0);yy,xx=points.max(axis=0)+1
    bounds=[max(0,int(x)+roi[0]-pad),max(0,int(y)+roi[1]-pad),min(reader.width,int(xx)+roi[0]+pad),min(reader.height,int(yy)+roi[1]+pad)]
    lost=original&foreground&~negative&~keep
    # This should be zero by construction, but it checks the actual native support,
    # not an exported PNG hash. Human essential-content retention is separate.
    if lost.any():metadata=True;flags.append('NATIVE_SCENE_SUPPORT_NOT_CONTAINED')
    if ((x==0 and roi[0]>0) or (y==0 and roi[1]>0) or (xx==rgb.shape[1] and roi[2]<reader.width) or (yy==rgb.shape[0] and roi[3]<reader.height)):
        metadata=True;flags.append('NATIVE_CONTINUATION_OUTSIDE_ANALYSIS_CONTEXT')
    if overlap(bounds,b)<area(b)*.65:
        metadata=True;flags.append('LARGE_FRAMING_CHANGE_KEEP_SOURCE_ALTERNATIVE')
    paint_bounds=[int(x)+roi[0],int(y)+roi[1],int(xx)+roi[0],int(yy)+roi[1]]
    if overlap(paint_bounds,b)<area(paint_bounds):flags.append('NATIVE_PAINT_EXTENDS_PREDICTED_FRAME')
    if negative[int(y):int(yy),int(x):int(xx)].any():flags.append('EMBEDDED_OPTIONAL_CONTENT_REMAINS_IN_RECTANGLE')
    padded=np.pad(keep,((0,(-keep.shape[0])%grid),(0,(-keep.shape[1])%grid)))
    sampled=padded.reshape(padded.shape[0]//grid,grid,padded.shape[1]//grid,grid).any(axis=(1,3))
    native_mask=compact(sampled,[roi[0]//grid,roi[1]//grid])
    return {'bounds':bounds,'source_review_only':metadata,'flags':flags,'native_support_hypothesis':native_mask.record() if native_mask else None,'evidence':{'model_bounds':b,'analysis_bounds':roi,'native_support_pixels':int(keep.sum()),'native_support_lost_pixels':int(lost.sum()),'canvas_color_hypothesis':canvas.tolist(),'optional_geometry_pixels':int(negative.sum()),'frame_area':area(b),'crop_area':area(bounds),'all_seeded_components_retained':len(seeded),'semantic_completeness':'UNESTABLISHED'}}
