"""Restore absent audit PNG rasters from source maps. Never produces gold labels."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from manga_tool.benchmark.dataset import atomic_json,file_hash,valid_box


def rebuild(root,destination):
    root=Path(root).resolve();out=Path(destination).resolve()
    if root==out:raise ValueError('Keep uploaded extraction unchanged; use a separate derived fixture directory')
    records=json.loads((root/'regression_cases.json').read_text())
    for name in ['source_originals','failed_crops','analysis_candidates','tests']:(out/name).mkdir(parents=True,exist_ok=True)
    for p in (root/'source_originals').glob('*.jpg'):shutil.copyfile(p,out/'source_originals'/p.name)
    for name in ['regression_cases.json','seam_guard.py','tests/test_regression.py']:shutil.copyfile(root/name,out/name)
    provenance=[]
    for c in records['cases']:
        if not re.fullmatch(r'[A-Za-z0-9_-]+',c['id']) or c['gold_status']!='NONE':raise ValueError('Unexpected audit record identity/approval')
        pieces=[];y=0
        for item in c['analysis_source_map']:
            if not re.fullmatch(r'S\d+',item['source_id']):raise ValueError('Unsafe source ID')
            p=root/'source_originals'/(item['source_id']+'.jpg')
            if file_hash(p)!=item['source_sha256']:raise ValueError('Changed source')
            with Image.open(p) as im:piece=im.crop(valid_box(item['original_box'],*im.size)).convert('RGB')
            if item['output_y_range']!=[y,y+piece.height]:raise ValueError('Noncontiguous source rows')
            y+=piece.height;pieces.append(piece)
        if len({im.width for im in pieces})!=1:raise ValueError('Different-width join')
        result=Image.new('RGB',(pieces[0].width,y));y=0
        for im in pieces:result.paste(im,(0,y));y+=im.height;im.close()
        if list(result.size)!=c['analysis_size']:raise ValueError('Incorrect joined geometry')
        result.save(out/'analysis_candidates'/(c['id']+'_NOT_GOLD.png'));result.close()
        p=root/'source_originals'/(c['previous_source_ids'][0]+'.jpg')
        if file_hash(p)!=c['previous_source_sha256']:raise ValueError('Changed historical source')
        with Image.open(p) as im:im.crop(valid_box(c['previous_box'],*im.size)).convert('RGB').save(out/'failed_crops'/(c['id']+'_PREVIOUS.png'))
        provenance.append({'id':c['id'],'user_status':c['user_status'],'gold_status':'NONE','previous_png_encoding':'Missing from supplied ZIP; decoded raster rebuilt from source coordinates.','analysis_crop':'Source-backed unapproved assistant hypothesis, not correct-label geometry.'})
    atomic_json(out/'RECONSTRUCTION_PROVENANCE.json',{'audit_metadata_sha256':file_hash(root/'regression_cases.json'),'cases':provenance,'human_verified_reference_count':0})
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('audit',type=Path);p.add_argument('destination',type=Path);a=p.parse_args();print(rebuild(a.audit,a.destination))
