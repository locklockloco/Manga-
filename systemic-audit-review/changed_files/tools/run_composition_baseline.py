"""Fresh unchanged detector on all available development chapters in a corpus."""
import argparse
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from manga_tool.benchmark.dataset import load_dataset,source_path,source_regions,atomic_json
from manga_tool.detection import propose_compositions,ALGORITHM_VERSION
from manga_tool.storage import resource_usage


def run(dataset,destination):
    data=load_dataset(dataset,True);root=Path(destination);root.mkdir(parents=True,exist_ok=True);start=time.monotonic();chapters=[]
    for c in data['chapters']:
        if not c.get('available') or c['split']!='development':continue
        sources=[dict(s,id=s['source_id'],path=str(source_path(data,c['chapter_id'],s)),mode='RGB',original_name=s['filename']) for s in c['source_files']]
        t=time.monotonic();items,_,_=propose_compositions(root/c['chapter_id'],sources,min_gutter=12,padding=4,vertical=True);outputs=[]
        for i,p in enumerate(items,1):
            only=bool(p.get('metadata_only') or p.get('review_task') or p.get('proposal_role')=='child')
            outputs.append({'id':c['chapter_id']+f'_BASE_{i:04d}','bounds':p['bounds'],'metadata_only':only,'kind':'ambiguous' if only else 'artwork','status':'needs_review' if only else 'proposed','human_approved':False,'source_regions':source_regions(c,p['bounds']),'flags':p.get('ambiguity_flags',[]),'native_evidence':p.get('artwork_layers',{})})
        chapters.append({'chapter_id':c['chapter_id'],'outputs':outputs,'review_tasks':[],'seconds':time.monotonic()-t})
    result={'dataset_sha256':data['dataset_sha256'],'algorithm_version':ALGORITHM_VERSION,'chapters':chapters,'seconds':time.monotonic()-start,'resources':resource_usage(root),'human_verified_references':0,'actual_accuracy':None}
    atomic_json(root/'predictions.json',result);return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('dataset',type=Path);parser.add_argument('-o','--output',type=Path,required=True);a=parser.parse_args();run(a.dataset,a.output)
