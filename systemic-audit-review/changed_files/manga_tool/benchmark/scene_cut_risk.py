"""Diagnostic-only native strip-boundary cuts; ordinary internal seams are fine."""
from PIL import Image
import numpy as np
from .audit_seam_guard import seam_evidence
from .dataset import source_path


def technical_cut_risks(dataset,chapter,bounds):
    risks=[];sources=chapter['source_files']
    for a,b in zip(sources,sources[1:]):
        seam=b['y0'];sides=[name for name,y in [('top',bounds[1]),('bottom',bounds[3])] if abs(y-seam)<=3]
        if not sides:continue
        if a['width']!=b['width'] or b.get('discontinuity_before'):
            risks.append({'seam_y':seam,'sides':sides,'needs_review':True,'reason':'source_discontinuity_unknown_alignment'});continue
        with Image.open(source_path(dataset,chapter['chapter_id'],a)) as aa,Image.open(source_path(dataset,chapter['chapter_id'],b)) as bb:
            left,right=bounds[0],min(bounds[2],aa.width,bb.width)
            top=np.asarray(aa.crop((left,max(0,aa.height-80),right,aa.height)).convert('RGB'));bottom=np.asarray(bb.crop((left,0,right,min(80,bb.height))).convert('RGB'))
        try:detail=seam_evidence(top,bottom)
        except ValueError:detail={'possible_illustration_across_strip_seam':None,'needs_review':True,'reason':'insufficient_native_band_for_seam_diagnostic'}
        risks.append({'seam_y':seam,'sides':sides,'source_ids':[a['source_id'],b['source_id']],'needs_review':detail.get('needs_review',bool(detail['possible_illustration_across_strip_seam'])),'diagnostic_only':True,**detail})
    return risks
