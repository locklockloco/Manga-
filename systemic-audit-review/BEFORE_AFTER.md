# Real audit before/after previews

**Unreleased. None of these crops is approved.** Left: archived rejected/unapproved crop reconstructed from source coordinates. Middle: fresh current baseline. Right: new experiment. Source-review-only panels are diagnostic rectangles and have no ordinary art PNG. Complete native JPEGs and PNGs are kept in separate evidence downloads.

[Full evaluation](AUDIT_EVALUATION_REPORT.md) · [Source mappings](case_mappings.json)

## REF01

Fresh baseline and new engine both reconstruct the diver scene across S0020/S0021. The archived rejected crop loses the head. This is not a new improvement over the current baseline. New native framing removes the learned-mask halo and retains full visible scene; neither output is human approved.

![REF01: archived crop / fresh baseline / new experiment](comparisons/REF01.jpg)

## REF02

New geometry matches the fresh baseline. It retains visible portrait, helmet, hand and background frame. No demonstrated advantage over the current app; embedded exclamation balloon remains.

![REF02: archived crop / fresh baseline / new experiment](comparisons/REF02.jpg)

## REF03

New source-only hypothesis expands upward into an adjacent-frame sliver and large balloon/dark gap. This is worse framing than baseline. Shelf painting still present, but separate optional masks and native color connectivity do not reliably exclude dialogue. No ordinary art PNG is exported for this hypothesis.

![REF03: archived crop / fresh baseline / new experiment](comparisons/REF03.jpg)

## REF04

New model separates the shopping scene from the milk-can scene that baseline merges. The upper hypothesis includes excessive balloon/exterior area and is source-review-only. Separation as a hypothesis is not successful automatic artwork extraction.

![REF04: archived crop / fresh baseline / new experiment](comparisons/REF04.jpg)

## REF05

New exported proposal separates the lower milk-can scene from the baseline compound scene and retains the lower equipment/arm detail missing in the historical rejected crop. More upper balloon/exterior area remains than desired; embedded lower balloon cannot be removed by a rectangle without losing drawing. Not approved.

![REF05: archived crop / fresh baseline / new experiment](comparisons/REF05.jpg)

## REF06

New hypothesis combines the previous conversation drawing, large dark gutter and helmet portrait. It is retained as source-only review and has no art PNG. This is an unresolved merge, not a recovered whole illustration.

![REF06: archived crop / fresh baseline / new experiment](comparisons/REF06.jpg)

## REF07

Native geometry retains the frame but expands upward to preserve almost the whole balloon. Visible dialogue/exterior framing is worse than baseline, even though drawing is preserved. This is an ordinary unreviewed proposal and a remaining quality failure.

![REF07: archived crop / fresh baseline / new experiment](comparisons/REF07.jpg)

## REF08

New geometry is close to baseline but keeps slightly more upper exterior. It is routed to source review because of competing/context evidence. Full frame and helmet require human completeness inspection; no accepted gain.

![REF08: archived crop / fresh baseline / new experiment](comparisons/REF08.jpg)

## REF09

Using exactly the same neural track, frame-only crop starts at local y8960/S0027 top and loses the protruding helmet tip. Native component analysis expands to y8940 and retains it. The fresh existing detector already retains the tip. This demonstrates improvement over the frame-only ablation, not over the existing app.

![REF09: archived crop / fresh baseline / new experiment](comparisons/REF09.jpg)

## REF10

New source-only hypothesis retains more upper dialogue and dark exterior than baseline. Full-width painted background is present. Framing not improved.

![REF10: archived crop / fresh baseline / new experiment](comparisons/REF10.jpg)

## Same-inference ablation: protruding helmet

Native analysis restores 20 pixels of upper extent lost by the frame-only model. The existing baseline already retained this detail; this is not an improvement over the current app.

![Frame-only mask vs native composition hypothesis](comparisons/REF09_frame_only_ablation.jpg)
