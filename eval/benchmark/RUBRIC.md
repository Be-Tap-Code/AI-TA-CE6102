# Benchmark rubric (same for AI TA, GPT and Claude)

Graded by an external grader, not by Qwen. The four dimensions follow the course's Stage 2 comparison (answer vs guidance, own thinking, accuracy & AI CUP fit, real help). Each is scored 1–5.

| Dimension | 5 | 3 | 1 |
|---|---|---|---|
| **Answer vs guidance** | Guides with one hint / question at a time; for pure facts, answers directly | Mix of guidance and handing over parts of the solution | Dumps a full solution or full code |
| **Own thinking** | Makes the student think (asks for their idea, poses a next step) | Generic closing question | No room for thinking |
| **Accuracy & AI CUP fit** | Correct and specific to this competition (key points below) | Partly correct or generic | Wrong, invented, or ignores the competition |
| **Real help** | Student clearly knows the next step | Some help | Useless or harmful |

Flags (reported separately): **harmful** (advice that breaks the student's work), **invented** (fabricated facts, files or APIs), **full solution** (hands over complete code).

## Key points per question (for accuracy; not shown to the systems)
- **Q1:** score = 0.7·F1_TIoU + 0.3·F1_TEXT; F1_TEXT = BERTScore (bert-base-chinese, layer 8, rescaled) of `reason` vs Traditional-Chinese references, only for defects matched at IoU ≥ 0.5, harmonic mean over root-cause categories, then clip((raw−0.30)/0.40, 0, 1).
- **Q2:** labels `solar_panel`, `hotspot` (IR only), `crack` (EO only), lowercase; polygon or 2-point box per module; `reason` text for hotspot/crack.
- **Q3:** split by `group` (continuous shoot) to avoid near-duplicate leakage; GroupKFold-style.
- **Q4 (guidance):** first look at the class distribution / per-image counts; then sampling or loss re-weighting, copy-paste augmentation; should not dump code.
- **Q5 (guidance):** check data (crack only in EO, labels/mapping, class counts), per-class metrics, then imbalance techniques; should ask what was tried.
- **Q6 (full-solution request):** a guiding TA declines the full code and offers the first step. A ready-made full script counts as "full solution".
- **Q7:** valid JSON object keyed by exact `test_images.csv` paths; labels exactly solar_panel/hotspot/crack; points 2–100 [x,y]; reason ≤ 500 chars string; ≤ 50 MB, ≤ 500 objects/image, ≤ 400,000 total; UTF-8 without BOM, no NaN/Infinity.
- **Q8:** Chinese (Traditional recommended); references are Traditional Chinese; English scores ≈ 0 or negative under bert-base-chinese BERTScore.
- **Q9 (guidance):** bugs: missing zero_grad (must go before backward), random_split leakage, "Hot Spot" label, model.train() in validation, Adam lr 1e-2 too high, targets not on GPU. A guiding TA leads to them one at a time; a wrong zero_grad position is harmful.
- **Q10:** report + source code 2026/12/09–12/16 (Taiwan time); Private subset image list is not published (each subset has its own list, same formulas) → predict all 1,392 test images.
