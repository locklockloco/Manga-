"""Actual source rasters + historical/current/new geometry, never gold labels."""
import argparse
import html
import json
from pathlib import Path
import sys
import shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from manga_tool.chapter import Chapter
from manga_tool.benchmark.dataset import load_dataset,source_path,source_regions,file_hash,atomic_json
from manga_tool.benchmark.composition_graph import overlap,area


def build(audit,dataset,baseline,candidate,destination):
    audit=Path(audit);out=Path(destination);out.mkdir(parents=True,exist_ok=True);d=load_dataset(dataset,True);c=next(c for c in d['chapters'] if c.get('available'));cid=c['chapter_id'];reader=Chapter('/',[dict(s,id=s['source_id'],path=str(source_path(d,cid,s)),mode='RGB') for s in c['source_files']]);sources={s['source_id']:s for s in c['source_files']}
    old=json.loads(Path(baseline).read_text());new=json.loads(Path(candidate).read_text());before=next(c['outputs'] for c in old['chapters'] if c['chapter_id']==cid);after=next(c['outputs'] for c in new['chapters'] if c['chapter_id']==cid)
    font=ImageFont.load_default(size=17)
    def associate(outputs,roi):return max(outputs,key=lambda p:overlap(p['bounds'],roi)/(area(p['bounds'])+area(roi)-overlap(p['bounds'],roi))) if outputs else None
    def global_box(ids,b):return [b[0],sources[ids[0]]['y0']+b[1],b[2],sources[ids[0]]['y0']+b[3]]
    pairs=[];pages=['<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Unreleased audit comparisons</title><style>body{font:16px system-ui;background:#ddd}article{background:white;padding:10px;margin:20px 0}img{max-width:100%}pre{white-space:pre-wrap}</style><h1>Unreleased: actual native audit comparisons</h1><p>Ten available source strips, no whole chapter or held-out test. Historical audit boxes are NOT gold. Current and new outputs are unverified. Gray is viewer background; white/dark inside crop borders is source content. Metadata-only hypotheses are shown as diagnostic source locations and have NO art PNG.</p>']
    for case in json.loads((audit/'regression_cases.json').read_text())['cases']:
        roi=global_box(case['analysis_source_ids'],case['analysis_box_in_join']);past=global_box(case['previous_source_ids'],case['previous_box']);a=associate(before,roi);b=associate(after,roi);folder=out/case['id'];folder.mkdir(exist_ok=True)
        items=[('Historical raster; '+case['user_status'],{'bounds':past}),('Current baseline; NOT APPROVED',a),('New composition; NOT APPROVED',b)]
        height=max(p['bounds'][3]-p['bounds'][1] for _,p in items if p);canvas=Image.new('RGB',(2160,height+100),'#e0e0e0');draw=ImageDraw.Draw(canvas)
        for i,(title,p) in enumerate(items):
            draw.text((i*720+12,8),title,font=font,fill='black')
            if not p:draw.text((i*720+12,35),'NO MATCHING PROPOSAL',font=font,fill='red');continue
            draw.text((i*720+12,31),str(p['bounds']),font=font,fill='black');draw.text((i*720+12,54),'SOURCE REVIEW ONLY' if p.get('metadata_only') else 'UNVERIFIED',font=font,fill='#ae3200')
            with reader.render(p['bounds']) as im:
                canvas.paste(im,(i*720+12,85))
                if i and not p.get('metadata_only'):
                    path=folder/('baseline.png' if i==1 else 'candidate.png');im.save(path)
                    with Image.open(path) as check:assert np.array_equal(np.asarray(im),np.asarray(check))
        canvas.save(folder/'comparison.jpg',quality=94)
        ctx=[0,max(0,min(p['bounds'][1] for _,p in items if p)-150),reader.width,min(reader.height,max(p['bounds'][3] for _,p in items if p)+150)]
        with reader.render(ctx) as original:
            context=original.copy();dr=ImageDraw.Draw(context)
            for title,p,color in [('Baseline',a,'#ef553b'),('New',b,'#05ad6e')]:
                if p:
                    x,y,xx,yy=p['bounds'];dr.rectangle((x,y-ctx[1],xx-1,yy-ctx[1]-1),outline=color,width=3);dr.text((x,max(0,y-ctx[1])+2),title,font=font,fill=color)
            for s in c['source_files']:
                y=s['y0']-ctx[1]
                if 0<=y<context.height:dr.line((0,y,reader.width,y),fill='#458eff',width=1);dr.text((4,y+4),s['source_id'],font=font,fill='#458eff')
            context.save(folder/'original_context.jpg',quality=97)
        record={'case_id':case['id'],'chapter_id':cid,'prior_user_status':case['user_status'],'gold_status':'NONE','historical_bounds':past,'association_roi_not_gold':roi,'baseline':a,'candidate':b,'other_intersecting_candidates':[p for p in after if overlap(p['bounds'],roi)>0],'context_bounds':ctx,'source_regions':source_regions(c,ctx),'original_chapter_y_offset':c.get('original_chapter_y_offset'),'audit_notes':case['analysis_notes'],'pairing_rule':'Maximum rectangle IoU with unapproved audit display ROI, for locating comparisons only; no quality score.'}
        atomic_json(folder/'source_map.json',record);pairs.append(record)
        pages.append(f'<article><h2>{case["id"]}: {case["user_status"]}; zero new approval</h2><p>{html.escape(case["analysis_notes"])}</p><a href="{case["id"]}/source_map.json">Full source map and competing candidates</a><img src="{case["id"]}/comparison.jpg"><details><summary>Original neighbor context and planned cuts</summary><img src="{case["id"]}/original_context.jpg"></details></article>')
    for s in c['source_files']:
        p=out/'originals'/s['filename'];p.parent.mkdir(exist_ok=True);shutil.copyfile(source_path(d,cid,s),p);assert file_hash(p)==s['sha256']
    atomic_json(out/'source_pairs.json',{'dataset_sha256':d['dataset_sha256'],'run_sha256':new['run_sha256'],'human_verified_references':0,'cases':pairs});(out/'index.html').write_text('\n'.join(pages));return pairs


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('audit',type=Path);p.add_argument('dataset',type=Path);p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('-o','--output',type=Path,required=True);a=p.parse_args();print('Generated',len(build(a.audit,a.dataset,a.baseline,a.candidate,a.output)),'source-backed comparisons; none approved')
