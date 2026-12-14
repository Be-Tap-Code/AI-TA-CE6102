# Official facts summary (English digest of the organizer evaluation kit and dataset README)

Source: organizer evaluation kit `author-kit_1012/README.md` (2026/10/12) and the dataset supplement README. When this digest and the kit disagree, the kit wins.

## Labels and annotation conventions
- Exactly three label strings are valid: `solar_panel`, `hotspot`, `crack` (lowercase). Any other label (e.g. `Normal`, `Hot Spot`, `String Offline`) makes the whole file rejected.
- `hotspot` appears only in IR (thermal) images; `crack` appears only in EO (visible-light, also called RGB) images.
- `hotspot` and `crack` boxes cover the whole module, like `solar_panel`. One module gets one class only: an abnormal module is not also labelled `solar_panel`.
- EO and IR images with the same file name are a scene pair but are not pixel-aligned, and they are scored as independent images.
- Areas outside the annotated boxes are blacked out (de-identification) in both train and test images.

## Dataset layout
- Train: `train/{EO,IR}/{image,label}/train_NNNN.{jpg,json}`, 1,046 frames per modality. Labels are Labelme JSON with `shapes` (`label`, `points`, `shape_type: polygon`, `reason`).
- Test: `test/{EO,IR}/image/test_NNN.jpg` — 1,392 images (696 EO + 696 IR), listed in `test_images.csv`.
- `train_groups.csv` (columns `frame_id,group`): frames in the same group come from one continuous shoot, so validation should be split by group to avoid leakage between near-duplicate frames.

## Submission format
- One JSON object. Keys are the test image paths exactly as in `test_images.csv` (e.g. `test/EO/image/test_001.jpg`); values are lists of objects `{"label", "points", "reason"}`.
- `points`: 2–100 `[x, y]` pixel coordinates; 2 points = axis-aligned rectangle (opposite corners), 3+ points = polygon. Zero-area polygons are invalid (score 0 but still counted).
- `reason`: a string (max 500 characters) used only for `hotspot` and `crack`; blank or missing scores 0 when matched.
- No confidence field: every submitted object counts in the precision denominator.
- Whole-file rejection: file > 50 MB (52,428,800 bytes), > 500 objects in one image, > 400,000 objects in total, unknown image key, NaN/Infinity, BOM or non-UTF-8 encoding, non-string `reason`, invalid label.
- `python make_submission.py --template out.json` creates an empty template; `--check out.json` validates the format locally.

## Score
- Final score = 0.7 × F1_TIoU + 0.3 × F1_TEXT.
- F1_TIoU: per class, recall uses IoU × coverage of each ground truth by its best-overlapping prediction; precision uses IoU × (1 − overlap with other ground truths) per prediction; duplicate predictions on the same ground truth keep only the best one (the rest score 0 but stay in the denominator). F1 per class, then the mean over classes present in ground truth or predictions.
- Matching for the text score: same image and class, IoU ≥ 0.5 (exactly 0.5 counts), one-to-one, greedy by IoU. `solar_panel` is not matched.
- F1_TEXT: for each matched ground truth, s = BERTScore F1 of the `reason` against the reference descriptions (model `bert-base-chinese`, layer 8, `lang="zh"`, rescaled with the baseline). Mean s per root-cause category, harmonic mean across categories = raw; F1_TEXT = clip((raw − 0.30) / 0.40, 0, 1). If any category has no matched ground truth, or a category mean ≤ 0, F1_TEXT = 0.
- The reference descriptions are in Traditional Chinese, so `reason` should be written in Chinese (Traditional recommended); English reasons score about 0 or negative.

## What is NOT published
- The reference root-cause sentences and the list of root-cause categories.
- Which test images belong to the Public vs the Private leaderboard subset. The kit publishes neither image list. Public and Private are each scored on their own image list (a "subset") with the same formulas; only images in a subset's list count toward that subset's score, and predictions for other images do not affect it. So predict all 1,392 images in `test_images.csv`.
- The organizer baseline code (only its score, 0.6523, is published).

## Leaderboard and deliverables
- Up to 3 uploads per calendar day; the LAST valid submission (not the best) is used for the Private leaderboard and final ranking.
- Public and Private use the same scoring formulas, each on its own unpublished image list. The Private submission dates below are not a description of which images are in the Private subset.
- Private Leaderboard submission window (planned): 2026/12/01 10:00:00 to 2026/12/04 23:59:59 Taiwan time (UTC+8), up to 3 uploads per calendar day. This is only the time window for uploading; it says nothing about which test images are scored. The actual schedule follows the organizer's official announcement.
- Private leaderboard announced 2026/12/09; report and source code submission 2026/12/09–2026/12/16; final ranking 2027/01/13.
- Predictions must be generated automatically by the team's own model: manually labelling or editing test data or predictions is forbidden. Code, weights or test-derived features must not be shared privately between teams.
