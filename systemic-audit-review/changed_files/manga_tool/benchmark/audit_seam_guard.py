"""Conservative diagnostic guardrail, not a detector or an auto-cropper.

Given consecutive *original* source strips, flag likely continuous illustration
at the technical seam. A warning means *inspect and possibly expand context*;
it does not prove these two strips form one composition and must not trigger
an automatic merge. Pixel values are never modified.
"""
from __future__ import annotations
import numpy as np


def seam_evidence(last_strip, next_strip, band=40):
    a=np.asarray(last_strip,dtype=np.uint8)
    b=np.asarray(next_strip,dtype=np.uint8)
    if a.ndim!=3 or b.ndim!=3 or a.shape[2]!=3 or b.shape[2]!=3:
        raise ValueError('RGB image arrays required')
    if a.shape[1]!=b.shape[1] or a.shape[1]<100 or min(a.shape[0],b.shape[0])<band+2:
        raise ValueError('source strips need same native width and sufficient height')
    band=min(band,a.shape[0],b.shape[0])
    last=a[-band:].astype(np.int16);first=b[:band].astype(np.int16)
    # Absolute seam color change. JPEG tiles can have small compression jitter.
    diff=np.abs(a[-1].astype(np.int16)-b[0].astype(np.int16)).mean(axis=1)
    q90=float(np.quantile(diff,.90))
    # Textured art can change sharply between adjacent native rows. Compare
    # seam discontinuity to the local native row-to-row variation to avoid
    # rejecting high-contrast continuous hatch/line patterns.
    top=a[-12:].astype(np.int16)
    bottom=b[:12].astype(np.int16)
    internal=np.concatenate((np.abs(np.diff(top,axis=0)).mean(axis=2),
                             np.abs(np.diff(bottom,axis=0)).mean(axis=2)),axis=0)
    local_q90=float(np.median(np.quantile(internal,.9,axis=1)))
    # Detect actual crossing picture structure rather than an empty black/white
    # page band. Combined gray gradient densities require BOTH horizontal and
    # vertical image structure. Not sufficient alone to call it a single panel.
    g=np.concatenate((last,first),axis=0).mean(axis=2)
    dx=float((np.abs(np.diff(g,axis=1))>18).mean())
    dy=float((np.abs(np.diff(g,axis=0))>18).mean())
    activity=bool(dx>.035 and dy>.055 and g.std()>18)
    continuous=bool(q90<=max(40,2*local_q90+8) and activity)
    return {'possible_illustration_across_strip_seam':continuous,
            'seam_color_change_90pct':round(q90,2),
            'local_native_row_change_90pct':round(local_q90,2),
            'horizontal_ink_edge_fraction':round(dx,4),
            'vertical_ink_edge_fraction':round(dy,4),
            'diagnostic_only':True}


def crop_needs_prior_strip_context(candidate_source_y0, previous_strip, current_strip):
    """Boundary-first warning; only relevant to crops that begin at y=0."""
    if candidate_source_y0>3:return {'needs_review':False,'reason':'crop_not_at_start_of_source_strip'}
    evidence=seam_evidence(previous_strip,current_strip)
    return {'needs_review':evidence['possible_illustration_across_strip_seam'],
            'reason':'candidate_touches_technical_strip_edge_with_possible_continuation' if evidence['possible_illustration_across_strip_seam'] else 'no_high_confidence_continuation',
            **evidence}
