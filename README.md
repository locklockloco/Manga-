# New unreleased systemic-audit engineering — 2026-11-28

This is **new implementation**, not the older research backup. It is **not production-ready, not a new app release, and not merged into main**.

[Download updated complete source ZIP](systemic-audit-review/Manga_Audit_Engineering_2026-11-28.zip) — 406,510 bytes.

[Read the fresh evaluation report](systemic-audit-review/AUDIT_EVALUATION_REPORT.md) · [Real before/after previews](systemic-audit-review/BEFORE_AFTER.md) · [Test results](systemic-audit-review/AUDIT_TEST_RESULTS.md) · [Exact source diff](systemic-audit-review/unreleased_changes.patch) · [Browse changed files](systemic-audit-review/changed_files) · [Build identity](systemic-audit-review/DELIVERY_INDEX.json)

Implemented: two-scale overlapping scene masks, constrained chapter-wide grouping, native-pixel composition support, source-only alternatives/coverage tasks, safe experiment identity/checkpoints, pause/cancel/resume, and actual exported-file hash repair. Existing production source/revision/manual-review protections are retained.

Fresh real input: only CH01 S0020–S0029 (10 native strips). Full CH01/CH05 and untouched/style originals are unavailable now. Multi-chapter infrastructure has synthetic tests; no fresh native multi-chapter accuracy claim is made. Overall precision/recall remain N/A with zero human-approved labels.

Actual visual results are mixed: one compound layout separates as hypotheses and the native layer restores a helmet tip missed by a frame-only ablation, but dialogue expansion, scene merges and review overload remain. Default detector adoption is blocked.

New source SHA-256: `b56aca9c1539983b62666a73ae9ce54a198bd9ee12d562c7e6170defe69e8ddc`. Old backup SHA-256: `a2557002caebf86fb34ea77dba76dbd73ea2b3bcca47631c3e3e2db02df20caa`. The archives differ; 21 files changed, with a patch checked to reproduce this source from the old ZIP.

Read AUDIT_IMPLEMENTATION.md in the source ZIP. New command: `python -m manga_tool research composition-trial --help`. Existing supervised app: `python start.py`. Native Windows/macOS/GPU and fresh 200/500 native-strip validation remain untested. No model weights or original full source strips are published here.
