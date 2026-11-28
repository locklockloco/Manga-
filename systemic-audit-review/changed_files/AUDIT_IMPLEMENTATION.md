# New unreleased audit implementation — 2026-11-28

This source snapshot contains new implementation; it is not the previous research ZIP. See `BUILD_IDENTITY.json`, `unreleased_changes.patch`, `AUDIT_EVALUATION_REPORT.md` and `AUDIT_TEST_RESULTS.md` in the delivery/review branch. The default production detector remains unchanged because the new experiment fails quality acceptance. No new application version or accepted automated mode is released.

New commands:

```sh
python -m pip install -r requirements.txt
python tools/fetch_scene_layers.py models/scene_layers.onnx
python -m manga_tool research composition-trial evidence/corpus/dataset.json -o runs/composition --weights models/scene_layers.onnx --config benchmark_spec/composition_graph_config.json
python -m manga_tool research composition-score evidence/corpus/dataset.json --pred runs/composition/predictions.json -o runs/composition/score.json
```

The corpus format and native annotation interface are retained. For multiple complete chapter archives use the existing `research init-corpus` plan workflow in GENERAL_REDESIGN.md. Only development chapters enter this development runner; missing/held-out chapters are refused. All source hashes are validated before checkpoint reuse and again after computation. A partial audit window does not become a full chapter merely by assigning a chapter ID.

To reproduce from this specific audit alone:

```sh
python tools/prepare_audit_corpus.py path/to/extracted_audit -o evidence/corpus/dataset.json
python tools/run_composition_baseline.py evidence/corpus/dataset.json -o runs/baseline
python -m manga_tool research composition-trial evidence/corpus/dataset.json -o runs/composition --weights models/scene_layers.onnx --config benchmark_spec/composition_graph_config.json
python tools/compare_systemic_audit.py path/to/extracted_audit evidence/corpus/dataset.json runs/baseline/predictions.json runs/composition/predictions.json -o comparisons
python tools/rebuild_audit_fixtures.py path/to/extracted_audit derived_audit
python -m pytest -q -m 'not large'
python -m pytest -q derived_audit/tests
```

For byte-identical saved dataset identity, use the delivered frozen `corpus/dataset.json` and its adjacent storage relocation sidecar. Regenerating a corpus in a different location creates a separately identified experiment, rather than silently reusing old results.

The model is `chiqui7/yolo11-manga-seg`, pinned revision `7f5f5c0464f2eeb57282f16da760eb8828a8716a`, 41,227,478 bytes, SHA-256 `d87389af4350954143a216bcfe40fd2ad93312cb136534e6073c9c740d98b646`. [Model card](https://huggingface.co/chiqui7/yolo11-manga-seg/tree/7f5f5c0464f2eeb57282f16da760eb8828a8716a) declares MIT; training-data provenance and downstream deployment clearance are unestablished. Weights are not bundled, automatically downloaded, or accepted for production. Actual tests used local CPU/OpenCV 5.1.0/Pillow 13.0.0 on Linux. Native Windows/macOS/GPU remain untested. Existing `python start.py` still starts the retained supervised application.

The new engine uses overlapping views at two scales, four learned region categories, constrained cross-view mask association, majority support with union alternatives, and native pixel-component evidence that retains all scene-seeded components. It targets composition support rather than faces. It never paints source pixels or forces an aspect ratio. Native color connectivity remains fallible: it can also retain lettering or bridge scenes. Model frames are not complete-art ground truth.

All saved artwork remains unverified. Source-only tasks get no art PNG. Six ordinary unverified proposals were exported in the available real-window test; several have poor framing. Existing immutable revisions, source-integrity protections and manual corrections in the production application were not replaced or edited. Research exports have independent checksummed immutable rasters and repairable projections. Reclassification hides only a public projection and retains immutable history.

Pause/cancel between stages using `control.json` in the experiment folder:

```json
{"action":"pause"}
```

Use `run` or `cancel` as the other actions and rerun the same command to resume. Completed mask checkpoints are validated and reused; changed source/settings/chapter/model/code require a new experiment folder. Damaged public PNGs are checked against real file hashes and atomically repaired from valid immutable revisions. A damaged immutable revision fails clearly and preserves originals/history rather than being trusted or silently replaced.

The new masks, source-local unclassified-content tasks and diagnostic seam warnings aid review. They do not establish semantic coverage, complete-character detection or actual quality accuracy. Positive texture at a crop cut is not permission to merge scenes. Normal technical seams inside a reconstructed crop are not suspicious cut boundaries.
