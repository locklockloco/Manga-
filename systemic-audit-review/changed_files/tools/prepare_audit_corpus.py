"""Freeze supplied audit ORIGINALS as a partial development corpus, not gold."""
import argparse
from pathlib import Path
import re
import shutil
import sys
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from manga_tool.benchmark.dataset import file_hash,freeze_dataset,atomic_json


def prepare(audit,destination,chapter_id='CH01_AUDIT'):
    audit=Path(audit);dest=Path(destination)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',chapter_id):raise ValueError('Unsafe chapter ID')
    items=sorted((audit/'source_originals').glob('*.jpg'))
    if not items or any(not re.fullmatch(r'S\d+',p.stem) for p in items):raise ValueError('Expected original source IDs S####.jpg')
    target=dest.parent/'sources'/chapter_id;target.mkdir(parents=True,exist_ok=True);records=[];y=0;previous=None
    for p in items:
        n=int(p.stem[1:]);out=target/p.name
        if out.exists() and file_hash(out)!=file_hash(p):raise ValueError('Destination contains a different original')
        if not out.exists():shutil.copyfile(p,out)
        with Image.open(out) as im:im.verify()
        with Image.open(out) as im:w,h=im.size
        records.append({'source_id':p.stem,'filename':p.name,'path':str(out.resolve()),'sha256':file_hash(out),'bytes':out.stat().st_size,'width':w,'height':h,'order':n,'y0':y,'y1':y+h,'discontinuity_before':['missing_source_id_range'] if previous is not None and n!=previous+1 else []});y+=h;previous=n
    c={'chapter_id':chapter_id,'split':'development','available':True,'acquisition':'Partial native source range supplied with audit; not a complete chapter','source_files':records,'image_width':max(s['width'] for s in records),'image_height':y,'reading_direction':'ltr','partial_source_range':True,'exhaustively_labeled':False}
    if len({s['height'] for s in records})==1:c['original_chapter_y_offset']=(records[0]['order']-1)*records[0]['height']
    data=freeze_dataset(dest,[c],[{'id':'AUDIT_AVAILABLE_SOURCE_RANGE','chapter_id':chapter_id,'bounds':[0,0,c['image_width'],y]}],{'audit_metadata_sha256':file_hash(audit/'regression_cases.json'),'all_available_originals_used':True,'human_approved_reference_labels':0})
    atomic_json(dest.parent/'source_locations.json',{'dataset_sha256':data['dataset_sha256'],'sources':[{'chapter_id':chapter_id,'source_id':s['source_id'],'relative_path':'sources/'+chapter_id+'/'+s['filename'],'sha256':s['sha256']} for s in records]})
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('audit',type=Path);p.add_argument('-o','--output',type=Path,required=True);p.add_argument('--chapter',default='CH01_AUDIT');a=p.parse_args();print(prepare(a.audit,a.output,a.chapter)['dataset_sha256'])
