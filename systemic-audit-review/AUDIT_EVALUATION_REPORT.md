# Audit engineering implementation and fresh evaluation — 2026-11-28

**This is new source code, not the older research ZIP. It is an unreleased experiment, not an accepted application update.** The missing earlier experiment cannot be independently recovered from the previous workspace, so this report describes only the code and tests recreated/executed now. Earlier 279-strip/full-chapter claims are not used as evidence for this implementation.

**Quality decision: do not replace the default detector or release unattended extraction.** There are useful scene hypotheses and an independently demonstrated native-boundary rescue, but excessive dialogue/exterior area, merged scenes and too many review alternatives remain. Overall complete-artwork improvement over the current app has not been established.

## What actually changed

The old source ZIP has SHA-256 `a2557002caebf86fb34ea77dba76dbd73ea2b3bcca47631c3e3e2db02df20caa`. The updated archive, changed-file inventory and patch are recorded separately in BUILD_IDENTITY.json / DELIVERY_INDEX.json. The new CLI subcommands and these implementation files do not exist in that backup:

- `scene_layers.py`: four-class ONNX instance-mask inference with pinned weights, source-global mask coordinates and validated compressed mask checkpoints.
- `composition_graph.py`: two-scale overlapping chapter context, constrained scene grouping, majority support with retained union alternatives, and native-pixel connected-component composition evidence. It preserves all scene-seeded components rather than selecting a face, person or largest object.
- `scene_experiment.py`: multi-chapter development runner, strict job/input/model/settings/code/library identity, atomic checkpoints, pause/cancel/resume, source-only abstention, source-local unclassified-content tasks, immutable review rasters and checksum-verified repair of actual exported PNGs.
- `scene_evaluate.py`: explicit human-reference polygon/mask evaluation; no numeric quality score without genuine approved references. Inferred scenes cannot approve themselves.
- `scene_cut_risk.py` plus the supplied unchanged `audit_seam_guard.py`: crop-boundary-only warnings. Internal source seams are not cuts. Narrow/unknown evidence requests review without claiming a positive continuation or automatically merging.
- New CLI integration, audit taxonomy help, optional pinned downloader, portable fixture/corpus preparation, unchanged-baseline runner, source-backed comparison builder, and new regression tests.

The production runner, image source renderer, identity/pipeline/storage/repair code, existing detector, artwork boundary modules, batch queue and review application remain byte-identical to the recovered backup. Existing commands and manual correction protections are retained. New research outputs are isolated from production workspaces and never create human-approved artwork.

## Available data and what was not tested

The reattached audit is byte-identical to the previous supplied audit: 4,694,079 bytes, SHA-256 `dfae4b514825bedf4ff27fe58a3aa185c092c0635b97bdaefe066beaa92e6efc`. Its report, source maps, builder, seam diagnostic, regression tests, original JPEGs and comparisons were inspected.

**Only original CH01 strips S0020–S0029 are available now:** ten native 690×1280 JPEGs, processed unchanged and in original order. Their ten-strip coordinate system starts at S0020 y=0; its original chapter offset is 24,320 pixels. Source IDs and native pixel maps remain intact. This is not the full Chapter 1 archive. The recovered GitHub backups contain older previews/manifests, not the missing full native originals.

Fresh native input for complete CH01, CH05, unseen chapters and a different series/style is absent. They are recorded as unavailable, not counted as tested. Synthetic two-chapter tests validate isolation/restart infrastructure only. **No fresh native multi-chapter quality claim is made.**

The audit ZIP omits `failed_crops/` and `analysis_candidates/` despite referencing them in tests. A separate derived fixture tree reconstructs decoded RGB rasters from the unchanged sources and the exact provided maps. Historical PNG encodings were not supplied and were not recovered. The audit replacements remain unapproved assistant hypotheses. REF01/03/05/07/08 remain USER REJECTED; the other five remain NOT APPROVED. Those decisions do not define correct target rectangles.

## Method and limits

Learned panel, bubble, text and SFX masks run on overlapping 1728- and 3456-pixel chapter views with 50% overlap. These are analysis views, not final crop heights or assumptions about source-strip boundaries. Mask association uses actual shared support within common visible context; distinct instances in the same view cannot be fused. Conflicts and open compositions retain source-review alternatives. Very long art that never appears vertically closed in any analysis view is withheld even if its union looks plausible; automatic long-composition acceptance remains a limitation.

Native analysis estimates exterior canvas color and connects visible non-optional source structure to all scene seeds, including disconnected seeded components. It can retain a helmet or prop protruding outside a learned frame. Optional masks influence geometry evidence only; saved source RGB is never painted, erased, inpainted, blended or resampled. No fixed output aspect ratio or face-close-up objective exists.

**A learned frame mask and color connectivity still do not identify complete artwork semantically.** Balloon outlines can connect to drawing edges; dark native canvas can be confused with intended backgrounds; missed frame hypotheses can swallow neighboring art. The native stage can rescue real protrusions and also expand into dialogue or another scene. These observed failures prevent adoption. No model was trained/fine-tuned on the audit or presented as a whole-art ground-truth model.

Configuration was frozen before new inference. No thresholds, weights or crop rules were tuned to a case after inspecting its outputs. Generic pause-state, checkpoint/dependency and diagnostic-unknown safeguards were tested during implementation. The final source ran again after these changes; its masks, bounds, source routing and native raster hashes match the preceding trial exactly. The final config hash is in protocol/config.sha256.

## Fresh operational results — not accuracy scores

| Measurement | Fresh available-input result |
|---|---:|
| Native originals processed | 10, CH01 S0020–S0029 only |
| Unchanged baseline raw records | 16 |
| Baseline metadata-only records | 3 |
| New inference views | 21 |
| New raw scene hypotheses | 19 |
| New ordinary unverified PNG proposals | 6 |
| New source-only hypotheses, no art PNG | 13 |
| Cross-source hypotheses, correctness unmeasured | 11 |
| Grouping conflicts | 1 |
| Unclassified visible-feature review tasks | 2 |
| Human-approved reference labels | 0 |
| Actual complete-art precision / recall / semantic mask IoU | **N/A** |
| Whole or held-out chapters quality-tested now | **0** |

Thirteen of nineteen hypotheses require source-only review. These are not nineteen verified distinct illustrations. A smaller export count, more abstention, successful text masking or two unknown-feature tasks is not improved artwork recall or source-coverage accuracy. The source-local feature audit can also miss uniform/low-contrast content; it is not an exhaustive semantic missing-art detector.

Final fresh baseline runtime: 37.69 seconds. Final new-run duration: **10.38 seconds**. Stage observations: model inference 7.62s; association 0.012s; native analysis 1.42s; unexplained-content audit 0.32s; PNG export 0.53s. Remaining elapsed time includes parsing, hashing and orchestration. New process peak RSS: **313,053,184 bytes**. CPU runs overlapped other work, so this is not a controlled speed benchmark. OpenCV 5.1 logged an unsupported target-setting warning in its new graph engine; it completed inference with CPU as the only available OpenCV target. GPU is untested.

## Inspected real images: gains and remaining failures

All ten paired audit comparisons, the five full-source two-strip viewports and key original-neighbor contexts were inspected by the assistant. This is not independent human gold labeling. Each case has source IDs, native coordinates, baseline/new IDs, retained alternatives and an explicit observation in VISUAL_FINDINGS.json / source_pairs.json.

| Case | Observation against freshly rerun baseline |
|---|---|
| REF01, S0020–S0021 | Both current methods retain complete visible divers across the source boundary. Archived rejected crop loses the head, but that defect is already absent in the current baseline. New geometry is identical to baseline here. |
| REF02, S0021 | Geometry matches baseline; visible helmet, hand, body and frame retained. No new framing gain. |
| REF03, S0022 | New hypothesis expands into large balloon/dark gap and a sliver of the previous scene. Worse framing; source-only, no art PNG. Shelf illustration and embedded balloon cannot be separated by erasing pixels or blindly removing the top. |
| REF04–REF05, S0022–S0023 | New hypotheses separate shopping and milk-can scenes merged by baseline. Upper hypothesis is still source-only and includes excess dialogue; lower exported draft retains lower equipment but also extra balloon/exterior area. This is not two accepted automatic crops. |
| REF06, S0024–S0025 | New source-only hypothesis combines two illustrations and dark gutter. Unresolved merge; not an artwork PNG. |
| REF07, S0026 | Frame/drawing retained, but new ordinary proposal expands upward to preserve most of the balloon. **Remaining artwork-first failure in an exported unverified PNG.** |
| REF08, S0026 | Similar visible frame to baseline; slightly more exterior. Source-review routing does not establish success. |
| REF09, S0026–S0027 | Same-inference mask-only ablation starts at local y8960 and clips the protruding helmet tip. Native analysis starts y8940 and retains it: **20 pixels of upper extent recovered**. Current baseline already starts y8940 too. This improves the frame-only ablation, not the current app. |
| REF10, S0029 | Full-width painting remains, but new source-only hypothesis adds upper dialogue/dark exterior. No accepted framing improvement. |

The full source-window views also expose overlapping duplicate fragments around scenes and dialogue. Those retained alternatives contribute to review overload; they are not counted as successful independent panels. The standalone S0055–S0065 SFX/text cases, S0176 portrait and both CH05 egg scenes cannot be retested without their native originals. Older results and resized screenshots are not substituted.

## Reliability and fresh tests

Final repository run: **240 passed, 19 skipped, 4 deselected in 239.68s (0:03:59)**. The suite was run against the final source, including the dependency/unknown-seam safeguards.

The final focused run passed **32 cases** in 1.24 seconds: 24 new engineering cases and the 8 supplied audit tests. This overlaps the repository suite; do not add the counts as independent quality observations. Tests cover source/chapter/settings/library mismatch, constrained reconstruction, protruding illustrated components, multiple characters/background, standalone text source-only routing, mask corruption/resource budgets, pause/cancel/crash/resume, public PNG corruption/truncation/missing/replacement, reversible hiding/restoration, interrupted atomic writes, immutable-history recovery and zero-reference approval gates.

Real completed replay used all 21 validated view checkpoints, **zero** new model inferences and identical chapter payloads in **1.89 seconds**. A deliberately damaged public PNG in a separate copy was repaired byte-for-byte from its valid immutable revision. All six actual new proposal PNGs matched their original source RGB crop rectangles exactly, all thirteen source-only hypotheses had no art PNG, and all ten original fingerprints remained unchanged.

These checks establish integrity and recovery behavior. They do not establish that crop boundaries include every required drawing. Existing app manual corrections/revisions were not replaced. No current user production workspace was available to migrate or audit directly; retained correction tests use their test fixtures.

Native Windows/macOS, GPU, genuine fresh 200/500-strip stress jobs, complete chapters and held-out/style quality remain untested for this implementation. The four large stress tests were excluded explicitly. No production-ready claim or numbered release is made.

## Reproduce and inspect the changed source

Use the complete updated source archive, not the old 353,161-byte backup. Its BUILD_IDENTITY.json and patch identify changed files. `python -m manga_tool research composition-trial --help` is one quick distinguishing check: the old ZIP lacks this command and the new scene modules. Install/run commands are in AUDIT_IMPLEMENTATION.md. The retained `python start.py` supervised app still works with its original detector.

Model: `chiqui7/yolo11-manga-seg`, revision `7f5f5c0464f2eeb57282f16da760eb8828a8716a`; 41,227,478 bytes, SHA-256 `d87389af4350954143a216bcfe40fd2ad93312cb136534e6073c9c740d98b646`. The primary card declares MIT; training-data provenance and downstream deployment clearance are unestablished. Weights are not included, downloaded at startup, or accepted for deployment. Inference was local; no original artwork was uploaded to a model service.

## What is still required

The next acceptance step needs complete original chapter inputs and independently reviewed complete-composition/essential-detail labels, optional text masks and negative examples. CH01/CH05 are development material, not unseen validation. Freeze the model/config before genuinely unseen chapters and another style, then measure complete-art recall/precision, cutoffs, merges/splits/duplicates, false-art exports, outside dialogue area, missed artwork and practical review time.

The ten unapproved audit replacements will not be promoted to reference truth to inflate scores. Until native multi-chapter and human-reference evaluation demonstrates improvement and the visible failures above are resolved, this implementation remains **unreleased research**.
