"""Learned region hypotheses. No predicted mask is a verified artwork label."""
from dataclasses import dataclass
import base64
import hashlib
import math
import zlib
import cv2
import numpy as np
from .dataset import file_hash


@dataclass
class Mask:
    bounds: list
    data: np.ndarray

    @property
    def pixels(self):return int(self.data.sum())

    def crop(self,box):
        a,b,c,d=self.bounds;x,y,xx,yy=max(a,box[0]),max(b,box[1]),min(c,box[2]),min(d,box[3])
        return None if x>=xx or y>=yy else Mask([x,y,xx,yy],self.data[y-b:yy-b,x-a:xx-a])

    def record(self):
        packed=np.packbits(self.data.reshape(-1)).tobytes()
        return {'bounds':self.bounds,'shape':list(self.data.shape),'pixels':self.pixels,'sha256':hashlib.sha256(packed).hexdigest(),'zlib_b64':base64.b64encode(zlib.compress(packed)).decode()}

    @classmethod
    def read(cls,value):
        shape=value['shape'];box=value['bounds']
        if len(shape)!=2 or any(type(n) is not int or n<=0 for n in shape) or math.prod(shape)>32000000:raise ValueError('Invalid mask allocation')
        if len(box)!=4 or any(type(n) is not int or n<0 for n in box) or [box[3]-box[1],box[2]-box[0]]!=shape:raise ValueError('Invalid mask coordinates')
        size=(math.prod(shape)+7)//8;decoder=zlib.decompressobj();bits=decoder.decompress(base64.b64decode(value['zlib_b64'],validate=True),size+1)
        if len(bits)!=size or not decoder.eof or decoder.unused_data or hashlib.sha256(bits).hexdigest()!=value['sha256']:raise ValueError('Damaged mask checkpoint')
        result=cls(box,np.unpackbits(np.frombuffer(bits,np.uint8))[:math.prod(shape)].reshape(shape).astype(bool))
        if result.pixels!=value['pixels']:raise ValueError('Mask pixel-count mismatch')
        return result


def compact(data,origin):
    ys,xs=np.nonzero(data)
    if len(xs)==0:return None
    x,y,xx,yy=int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1
    return Mask([origin[0]+x,origin[1]+y,origin[0]+xx,origin[1]+yy],data[y:yy,x:xx])


def intersection(a,b):
    box=[max(a.bounds[0],b.bounds[0]),max(a.bounds[1],b.bounds[1]),min(a.bounds[2],b.bounds[2]),min(a.bounds[3],b.bounds[3])]
    aa,bb=a.crop(box),b.crop(box)
    return 0 if aa is None or bb is None else int((aa.data&bb.data).sum())


class SceneModel:
    classes=('bubble','panel','sfx','text')

    def __init__(self,weights,config):
        if file_hash(weights)!=config['model_sha256']:raise ValueError('Wrong model fingerprint')
        self.config=config;cv2.setNumThreads(config['cpu_threads']);self.net=cv2.dnn.readNetFromONNX(str(weights))
        self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV);self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)

    def predict(self,image,box,view_id):
        cfg=self.config;rgb=np.asarray(image.convert('RGB'));h,w=rgb.shape[:2];scale=cfg['model_long_edge']/max(h,w)
        nw,nh=round(w*scale),round(h*scale);mw,mh=math.ceil(nw/32)*32,math.ceil(nh/32)*32;dx,dy=(mw-nw)//2,(mh-nh)//2
        padded=np.full((mh,mw,3),114,np.uint8);padded[dy:dy+nh,dx:dx+nw]=cv2.resize(rgb,(nw,nh))
        self.net.setInput(np.ascontiguousarray(padded.transpose(2,0,1)[None].astype(np.float32)/255))
        result=self.net.forward(self.net.getUnconnectedOutLayersNames());rows=next((a for a in result if a.ndim==3),None);proto=next((a for a in result if a.ndim==4),None)
        if rows is None or proto is None or rows.shape[:2]!=(1,40) or proto.shape[1]!=32:raise ValueError('Unsupported ONNX output contract')
        rows=rows[0].T;proto=proto[0];grid=cfg['mask_grid'];gw,gh=math.ceil(w/grid),math.ceil(h/grid);origin=[box[0]//grid,box[1]//grid]
        px=((np.arange(gw,dtype=np.float32)*grid+grid/2)*nw/w+dx)*proto.shape[2]/mw-.5
        py=((np.arange(gh,dtype=np.float32)*grid+grid/2)*nh/h+dy)*proto.shape[1]/mh-.5;mx,my=np.meshgrid(px,py)
        cx=(np.arange(gw)*grid+grid/2)*nw/w+dx;cy=(np.arange(gh)*grid+grid/2)*nh/h+dy
        found=[]
        for kind,category in enumerate(self.classes):
            selected=rows[rows[:,4+kind]>=cfg['confidence']];boxes=[];scores=[];coeff=[]
            for row in selected:
                a,b,ww,hh=map(float,row[:4]);boxes.append([round(a-ww/2),round(b-hh/2),max(1,round(ww)),max(1,round(hh))]);scores.append(float(row[4+kind]));coeff.append(row[8:])
            if not boxes:continue
            for index in np.asarray(cv2.dnn.NMSBoxes(boxes,scores,cfg['confidence'],cfg['nms_iou'])).reshape(-1):
                k=int(index);x,y,ww,hh=boxes[k];logits=(coeff[k]@proto.reshape(32,-1)).reshape(proto.shape[1:]);values=cv2.remap(logits,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=-100)
                inside=(cx[None,:]>=x)&(cx[None,:]<x+ww)&(cy[:,None]>=y)&(cy[:,None]<y+hh);mask=compact((values>0)&inside,origin)
                if mask is None:continue
                native=[max(box[0],math.floor((x-dx)*w/nw)+box[0]),max(box[1],math.floor((y-dy)*h/nh)+box[1]),min(box[2],math.ceil((x+ww-dx)*w/nw)+box[0]),min(box[3],math.ceil((y+hh-dy)*h/nh)+box[1])]
                closed=mask.bounds[0]>origin[0]+1 and mask.bounds[1]>origin[1]+2 and mask.bounds[2]<origin[0]+gw-1 and mask.bounds[3]<origin[1]+gh-2
                # Full-width artwork can legitimately meet the chapter side edges.
                closed_y=mask.bounds[1]>origin[1]+2 and mask.bounds[3]<origin[1]+gh-2
                found.append({'id':f'{view_id}_{kind}_{k}','view_id':view_id,'view_box':box,'view_grid':[origin[0],origin[1],origin[0]+gw,origin[1]+gh],'category':category,'confidence':scores[k],'mask':mask,'model_box':native,'closed_vertical_context':closed_y,'closed_all_sides':closed})
        return found
