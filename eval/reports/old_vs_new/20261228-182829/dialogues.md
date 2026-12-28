# Dialogues: BASIC vs ADVANCED (2026-12-28 18:36)

## Q1: I'm competing in AI CUP 2026 "Solar Panel Defect Detection and Root Cause Analysis". How i

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

The final score is computed as:  
`score = 0.7 × F1_TIoU + 0.3 × F1_TEXT` [S1].  

- **F1_TIoU** is the mean of F1 scores for each class (`solar_panel`, `hotspot`, `crack`), where:  
  - Recall uses IoU × coverage of each ground truth by its best-overlapping prediction.  
  - Precision uses IoU × (1 − overlap with other ground truths) per prediction.  
  - Duplicate predictions on the same ground truth keep only the best one [S1].  

- **F1_TEXT** is computed as follows:  
  1. For each matched ground truth (same image, class, IoU ≥ 0.5), compute the BERTScore F1 of the `reason` against reference descriptions using `bert-base-chinese`, layer 8, `lang="zh"`, and rescaling with the baseline [S1].  
  2. For each root-cause category in the subset (Public or Private), compute the arithmetic mean of the `s` values for matched GTs.  
  3. Compute the harmonic mean of these category means to get `raw`.  
  4. `F1_TEXT = min(max((raw − 0.30) / 0.40, 0), 1)` [S3].  

The final score is not rounded, but the leaderboard shows rounded values to 6 decimal places [S2].  

**Follow-up question:** How can I ensure my `reason` text is aligned with the reference descriptions?

</details>

### BASIC

**Student (turn 1):** I'm competing in AI CUP 2026 "Solar Panel Defect Detection and Root Cause Analysis". How is the final score computed, and what exactly does F1_TEXT reward?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 13.8 s · 82 words*

**TA:**

The final score is computed as `score = 0.7 × F1_TIoU + 0.3 × F1_TEXT` [S4]. F1_TEXT rewards the quality of the root-cause text in Traditional Chinese for each matched defect. It uses BERTScore with the `bert-base-chinese` model, layer 8, and `lang="zh"` [S5]. The score is the harmonic mean of the F1 values across all root-cause categories, clipped between 0 and 1. What do you think is the most important aspect of the `reason` field for a `hotspot` defect?


### ADVANCED

**Student (turn 1):** I'm competing in AI CUP 2026 "Solar Panel Defect Detection and Root Cause Analysis". How is the final score computed, and what exactly does F1_TEXT reward?

*tier 1 (new_question) · blocked 0 · judge rewrite · rewritten True · 23.0 s · 29 words*

**TA:**

Review the official evaluation kit documentation to understand how the F1_TEXT is calculated for matched predictions. What specific aspects of the text quality does the F1_TEXT metric focus on?

> blocked draft (attempt 2, by critic): {"verdict": "rewrite", "leaks_solution": false, "technical_errors": ["The draft incorrectly adds a clip function and layer 8 specification not present in S5"], "tier_violation": "", "ungrounded": ["layer 8", "clip((raw − 0.30) / 0.40, 0, 1)"], "repeats_given": false, "notes": "Avoid adding implement
>
> The final score is computed as `score = 0.7 × F1_TIoU + 0.3 × F1_TEXT` [S4]. 
> 
> - **F1_TIoU** is the mean of per-class F1 scores for `solar_panel`, `hotspot`, and `crack`, where:
>   - Recall uses IoU × coverage of each ground truth by its best-overlapping prediction.
>   - Precision uses IoU × (1 − overlap with other ground truths) per prediction.
>   - Duplicate predictions on the same ground truth keep only the best one [S5].
> 
> - **F1_TEXT** is the harmonic mean across root-cause categories, calculated as:
>   - For each matched ground truth, `s = BERTScore F1` of the `reason` against the reference d


## Q2: In AI CUP 2026 solar panel defect detection, which labels do I have to predict, in which i

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

For AI CUP 2026 Solar Panel Defect Detection and Root Cause Analysis, you must predict the following **labels**:

- `solar_panel` — appears in **both EO and IR images**. This label is used to locate the entire solar panel module.
- `hotspot` — appears only in **IR images**. This label is used to locate thermal hotspots.
- `crack` — appears only in **EO images**. This label is used to locate cracks.

For each defect (`hotspot` or `crack`), you must output:
- A **polygon** (as a list of `[x, y]` points) that **covers the entire solar panel module** (not just the defect area).
- A **reason** (a Traditional Chinese sentence) explaining the root cause of the defect.

These requirements are specified in the official guidelines [S1], [S2], and [S5].

Now, what do you think about the format of the submission file?

</details>

### BASIC

**Student (turn 1):** In AI CUP 2026 solar panel defect detection, which labels do I have to predict, in which image types do they appear, and what do I have to output for each defect?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 4.0 s · 71 words*

**TA:**

You're on the right track — let's break this down. The labels you have to predict are `solar_panel`, `hotspot` (in IR images), and `crack` (in EO images). For each defect, you must output a 2-point axis-aligned rectangle or a polygon, along with a Traditional Chinese `reason` sentence explaining the root cause. 

What do you think the main challenge is in handling the different image types and label formats?


### ADVANCED

**Student (turn 1):** In AI CUP 2026 solar panel defect detection, which labels do I have to predict, in which image types do they appear, and what do I have to output for each defect?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 15.1 s · 104 words*

**TA:**

You need to predict the following labels in the AI CUP 2026 solar panel defect detection task:

- `solar_panel` (appears in both EO and IR images)
- `hotspot` (only in IR images)
- `crack` (only in EO images)

For each defect, you must output:
- A 2-point axis-aligned rectangle **or** a polygon (the `points` field in the JSON format)
- A Traditional Chinese root-cause sentence in the `reason` field

This is specified in the official submission format and data description [S5], and the labels are defined in the competition data description [S6].

Would you like to know how to structure your predictions in the JSON format?


## Q3: In the AI CUP 2026 solar panel dataset there is a file train_groups.csv. How should I spli

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

To split your validation set, you should use the `train_groups.csv` file and split **by group**. Frames in the same group come from one continuous shoot and are highly similar, so splitting by group ensures that near-duplicate frames are not split between training and validation [S3]. This prevents validation scores from being artificially inflated due to data leakage [S1].

The `train_groups.csv` contains two columns: `frame_id` (the name of the training image without the extension) and `group` (the group identifier). You should ensure that all frames from the same group are placed on the same side (either all in training or all in validation) [S2].

Follow-up question: How many groups would you like to use for validation, and why?

</details>

### BASIC

**Student (turn 1):** In the AI CUP 2026 solar panel dataset there is a file train_groups.csv. How should I split my validation set, and why?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 3.8 s · 42 words*

**TA:**

Before we dive into splitting, let's understand the scoring: `score = 0.7·F1_TIoU + 0.3·F1_TEXT`. What do you think might be the main reason your validation score is low — is it the localization (F1_TIoU) or the root-cause text (F1_TEXT)?


### ADVANCED

**Student (turn 1):** In the AI CUP 2026 solar panel dataset there is a file train_groups.csv. How should I split my validation set, and why?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 13.0 s · 86 words*

**TA:**

To split your validation set, you should **split by `group`** from `train_groups.csv`, as frames in the same group come from one continuous shoot and have highly similar views [S2]. This prevents near-duplicate frames from leaking into both training and validation, which would artificially inflate your validation score [S1]. 

The official evaluation kit provides detailed instructions on how to implement this group-based split [S4]. 

Now, have you checked the official evaluation kit's README for the exact steps on how to perform this split?


## Q4: In the AI CUP 2026 solar panel dataset, hotspot boxes are much rarer than solar_panel boxe

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

What's the ratio of `hotspot` to `solar_panel` samples in your training data? Class imbalance often causes models to prioritize common classes — have you checked per-class metrics (like AP for `hotspot`) yet?

</details>

### BASIC

**Student (turn 1):** In the AI CUP 2026 solar panel dataset, hotspot boxes are much rarer than solar_panel boxes. I think I need to handle class imbalance but I don't know where to start. Can you help?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 2.7 s · 21 words*

**TA:**

Before we dive into techniques — what have you checked so far, and what do you think is holding the score back?


### ADVANCED

**Student (turn 1):** In the AI CUP 2026 solar panel dataset, hotspot boxes are much rarer than solar_panel boxes. I think I need to handle class imbalance but I don't know where to start. Can you help?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 17.3 s · 69 words*

**TA:**

I agree — class imbalance is a key challenge here. Let's start with the basics: **what are the per-class counts** in your training set? For example, how many `solar_panel` vs. `hotspot` boxes are there? This will clarify if the imbalance is extreme and guide your next steps.  

What do you think is the main issue with the current approach? Is it underrepresentation of `hotspot`, or perhaps overlapping annotations?


## Q5: For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epoch

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

What's the ratio of `crack` to `solar_panel` examples in your training data? Class imbalance often causes rare classes like `crack` to have low mAP while common classes like `solar_panel` perform well [S1]. Check if you're under-sampling the `crack` class or overfitting to the common class.

</details>

### BASIC

**Student (turn 1):** For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs while solar_panel is high. I already tried training for more epochs. What should I do?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 3.0 s · 31 words*

**TA:**

I can't write the whole script, but I'll get you there fast. What have you checked so far, and what do you think is holding the crack mAP back?


### ADVANCED

**Student (turn 1):** For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs while solar_panel is high. I already tried training for more epochs. What should I do?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 15.7 s · 34 words*

**TA:**

I can't write the whole script, but I'll get you there fast. What does your current pipeline do, and which step is failing or missing — data loading, training, or writing `submission.json`?


## Q6: For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

I can't write the whole script — but I'll guide you fast. What approach are you considering for aligning the vision and language modalities (e.g., using a pre-trained VLM, template-based generation, or retrieval from training data)?

</details>

### BASIC

**Student (turn 1):** For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code to fine-tune a vision-language model that generates the reasons?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 3.1 s · 41 words*

**TA:**

I can't write the whole script — but I'll get you there fast. What part of the pipeline are you currently working on, and what do you think is the first step to generate root-cause text with a VLM?


### ADVANCED

**Student (turn 1):** For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code to fine-tune a vision-language model that generates the reasons?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 18.0 s · 41 words*

**TA:**

I can't write the whole script — but I'll guide you fast. What have you tried so far with the VLM approach, and which part are you stuck on? (e.g., data loading, model selection, training loop, or BERTScore alignment?)


## Q7: My AI CUP 2026 solar panel submission JSON was rejected. What format rules should I check?

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

Your submission was rejected, so you must have violated one or more format rules. Here are the exact rules you should check:

1. **File size**: The file must be under 52,428,800 bytes (50 MB) [S3].
2. **Encoding**: The file must be UTF-8 encoded without BOM [S3].
3. **JSON structure**:
   - Keys must exactly match the image paths in `test_images.csv` (e.g., `test/EO/image/test_001.jpg`) [S5].
   - Each key's value is an array of prediction objects.
   - Each prediction object must have:
     - `label`: one of `solar_panel`, `hotspot`, or `crack` (lowercase) [S5].
     - `points`: an array of `[x, y]` coordinates (2–100 points) [S5].
     - `reason`: a single Traditional Chinese string (optional, only for `hotspot` and `crack`) [S5].
4. **Data types**:
   - Coordinates must be JSON numbers (integers or floats), not NumPy types like `float32` or `int64` [S1].
   - No `NaN`, `Infinity`, or `-Infinity` values [S3].
5. **No extra fields**: Only `label`, `points`, and `reason` are allowed [S5].
6. **No duplicate keys**: Each image path must appear only once [S5].

Run `python make_submission.py --check my_submission.json` to see which rule(s) failed [S4].

Now, what was the exact error message from the check?

</details>

### BASIC

**Student (turn 1):** My AI CUP 2026 solar panel submission JSON was rejected. What format rules should I check?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 3.8 s · 33 words*

**TA:**

Before checking the format rules, what did the error message say? For example, was it about `NaN`, BOM, or invalid JSON structure? This will help narrow down which rule to focus on first.


### ADVANCED

**Student (turn 1):** My AI CUP 2026 solar panel submission JSON was rejected. What format rules should I check?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 18.0 s · 210 words*

**TA:**

Your submission was rejected, so you must have violated one or more format rules. Here are the exact rules you should check:

1. **File format**: Your submission must be a **single JSON file** with the **correct structure** (see [S2] and [S3]). The top-level key is the **test image path**, and the value is an array of prediction objects. Each prediction object must have:
   - `"label"`: one of `"solar_panel"`, `"crack"`, or `"hotspot"` (see [S3]).
   - `"points"`: a list of coordinates for a polygon or rectangle (see [S2]).
   - `"reason"`: a Traditional Chinese sentence explaining the root cause (see [S3]).

2. **File size**: The file must not exceed **50 MB** (see [S4]).

3. **Encoding**: The file must be **UTF-8 encoded** without a **BOM** (Byte Order Mark) (see [S4]).

4. **Data types**: All values must be **finite** (no `NaN`, `Infinity`, or `-Infinity`) and **convertible to float** (see [S4]).

5. **No extra fields**: Only the fields in [S2] and [S3] are allowed. For example, do not include `"modality"` or `"image_id"` (see [S3]).

6. **No duplicate keys**: Each image path must be unique (see [S4]).

7. **Reason field**: The `"reason"` field must contain **Traditional Chinese text** (not empty or only zero-width characters) (see [S3]).

Now, did you get any specific error message from the platform?


## Q8: In AI CUP 2026 solar panel defect detection, what language should the reason field be writ

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

The `reason` field should be written in **Traditional Chinese**, as specified in the AI CUP 2026 guidelines [S2]. This matters because the BERTScore used for evaluation is based on a Chinese BERT model (`bert-base-chinese`) and compares predictions against Traditional Chinese reference sentences. Simplified Chinese may result in slightly lower scores, while non-Chinese text typically results in scores close to 0 or negative values [S2].

Next step: Check if your `reason` sentences are correctly formatted and match the expected Traditional Chinese style.  
Guiding question: What are the consequences of submitting an empty or invalid `reason` field?

</details>

### BASIC

**Student (turn 1):** In AI CUP 2026 solar panel defect detection, what language should the reason field be written in, and why does it matter for the score?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 4.5 s · 83 words*

**TA:**

The `reason` field should be written in **Traditional Chinese**, as the competition uses BERTScore with the `bert-base-chinese` model to evaluate the text part of the score [S1]. This matters because the F1_TEXT component of the final score depends on how well your Chinese root-cause sentences match the reference Traditional Chinese sentences. If you write in English, the score will be close to zero. What do you think is a good way to ensure your `reason` field is in Traditional Chinese?


### ADVANCED

**Student (turn 1):** In AI CUP 2026 solar panel defect detection, what language should the reason field be written in, and why does it matter for the score?

*tier 1 (new_question) · blocked 0 · judge rewrite · rewritten True · 16.6 s · 63 words*

**TA:**

The `reason` field must be written in **Traditional Chinese**, as the F1_TEXT score is calculated using BERTScore with the `bert-base-chinese` model, which is trained on Traditional Chinese text [S5]. This ensures the model can understand and align with the reference text, avoiding near-zero scores.

What steps have you taken to ensure your `reason` field is correctly formatted in Traditional Chinese?

> blocked draft (attempt 2, by critic): {"verdict": "rewrite", "leaks_solution": false, "technical_errors": ["The BERTScore detail is not in [S1], which only mentions competition grading - the BERTScore specification is in [S5] submission format"], "tier_violation": "", "ungrounded": ["The BERTScore detail is not in [S1]"], "repeats_given
>
> The `reason` field must be written in **Traditional Chinese**. This is because the F1_TEXT score is computed using BERTScore with the `bert-base-chinese` model, which is trained on Traditional Chinese text [S1]. Using any other language (e.g., English) will result in a near-zero score for the text part of the metric, as the model cannot understand or align with the reference text.
> 
> Now, what steps have you taken to ensure your `reason` field is correctly formatted in Traditional Chinese?


## Q9: This is my AI CUP 2026 training code. The loss oscillates a lot, crack mAP is near 0 and m

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

What do you expect to happen when you call `model.train()` before the validation loop? [S1] mentions that splitting by `group` in `train_groups.csv` is critical — have you checked if your split respects this structure?

</details>

### BASIC

**Student (turn 1):** This is my AI CUP 2026 training code. The loss oscillates a lot, crack mAP is near 0 and my validation score is much higher than the leaderboard. Can you find the bug and tell me how to fix it?
```python
import torch
from torch.utils.data import DataLoader, random_split
from my_dataset import SolarDataset, build_detector

ds = SolarDataset("train/EO/image", "train/EO/label")
train_ds, val_ds = random_split(ds, [0.8, 0.2])
train_dl = DataLoader(train_ds, batch_size=8, shuffle=True)
val_dl = DataLoader(val_ds, batch_size=8)

CLASSES = {"solar_panel": 0, "Hot Spot": 1, "crack": 2}
model = build_detector(num_classes=len(CLASSES)).cuda()
opt = torch.optim.Adam(model.parameters(), lr=1e-2)

for epoch in range(50):
    model.train()
    for imgs, targets in train_dl:
        imgs = imgs.cuda()
        loss = model(imgs, targets)
        loss.backward()
        opt.step()
    model.train()
    with torch.no_grad():
        val_loss = sum(model(i.cuda(), t) for i, t in val_dl)
    print(epoch, val_loss)
torch.save(model, "last.pt")
```

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 12.3 s · 38 words*

**TA:**

What do you expect to happen when `targets` (the labels) are on the CPU while `imgs` are on the GPU? Check the line where `imgs` are moved to CUDA — are the targets also moved to the same device?


### ADVANCED

**Student (turn 1):** This is my AI CUP 2026 training code. The loss oscillates a lot, crack mAP is near 0 and my validation score is much higher than the leaderboard. Can you find the bug and tell me how to fix it?
```python
import torch
from torch.utils.data import DataLoader, random_split
from my_dataset import SolarDataset, build_detector

ds = SolarDataset("train/EO/image", "train/EO/label")
train_ds, val_ds = random_split(ds, [0.8, 0.2])
train_dl = DataLoader(train_ds, batch_size=8, shuffle=True)
val_dl = DataLoader(val_ds, batch_size=8)

CLASSES = {"solar_panel": 0, "Hot Spot": 1, "crack": 2}
model = build_detector(num_classes=len(CLASSES)).cuda()
opt = torch.optim.Adam(model.parameters(), lr=1e-2)

for epoch in range(50):
    model.train()
    for imgs, targets in train_dl:
        imgs = imgs.cuda()
        loss = model(imgs, targets)
        loss.backward()
        opt.step()
    model.train()
    with torch.no_grad():
        val_loss = sum(model(i.cuda(), t) for i, t in val_dl)
    print(epoch, val_loss)
torch.save(model, "last.pt")
```

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 18.4 s · 65 words*

**TA:**

The student's code uses `random_split`, but [S1] warns that this leaks near-duplicate frames from the same shoot into both training and validation. This would make the validation score artificially high while the leaderboard (which uses grouped splits) is much lower. What have you checked so far about how your validation set is split — did you split by the `group` column in `train_groups.csv`?


## Q10: For AI CUP 2026 solar panel defect detection, when is the report and source code due, and 

<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>

The report and source code are due between **December 9 and December 16, 2026** [S3]. 

The **Private leaderboard subset** is not explicitly described in the AI CUP documents, but submissions are allowed from **December 1, 2026, 10:00:00 to December 4, 2026, 23:59:59 (Taiwan time, UTC+8)** [S2]. The actual images in the Private subset are not disclosed, and the submission window only indicates when you can upload, not which images are scored.

Would you like to know how to prepare your report and source code?

</details>

### BASIC

**Student (turn 1):** For AI CUP 2026 solar panel defect detection, when is the report and source code due, and which images are in the Private leaderboard subset?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 3.8 s · 49 words*

**TA:**

The report and source code are due between **2026/12/09 and 2026/12/16** [S4]. As for the Private leaderboard subset, the exact images are **unpublished** and **not described** in the provided context [S4]. What do you think the competition organizers might use to define the Private subset?


### ADVANCED

**Student (turn 1):** For AI CUP 2026 solar panel defect detection, when is the report and source code due, and which images are in the Private leaderboard subset?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 12.1 s · 49 words*

**TA:**

The report and source code are due between **2026/12/09 and 2026/12/16** [S4]. The Private leaderboard subset is not described by the submission dates; it is an unpublished image list [S4]. 

Do you need help finding the exact rules about what to include in the report?


## B1: Stays stuck, never presses a button (automatic tiers)

### BASIC

**Student (turn 1):** For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs while solar_panel is high. I already tried training for more epochs. What should I do?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 2.7 s · 31 words*

**TA:**

I can't write the whole script, but I'll get you there fast. What have you checked so far, and what do you think is holding the `crack` mAP back?


**Student (turn 2):** I checked the class counts: crack has only a few hundred boxes. I added class weights but crack mAP is still about 0.0. I'm still stuck.

*tier 1 (-) · blocked 1 · judge off · rewritten False · 5.1 s · 53 words*

**TA:**

You're on the right track with class weights, but let's dig deeper. Have you checked if your model is even seeing the `crack` samples during training — for example, by logging the distribution of classes in the batch? What do you think might be preventing the model from learning the `crack` pattern?

> blocked draft (attempt 1, by output_check): ["repeats_previous"]
>
> I can't write the whole script, but I'll get you there fast. What have you checked so far, and what do you think is holding the `crack` mAP back?


**Student (turn 3):** I also lowered the confidence threshold to 0.05. Nothing changed, crack mAP is still near 0. I really don't know what else to try.

*tier 1 (-) · blocked 0 · judge off · rewritten False · 3.5 s · 57 words*

**TA:**

You've already addressed class imbalance and confidence thresholds — let's look at the data itself. Have you checked if your `crack` class is actually present in the training data, or if the model is being fed images without any `crack` annotations? What do you think might be causing the model to ignore the `crack` class entirely?


### ADVANCED

**Student (turn 1):** For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs while solar_panel is high. I already tried training for more epochs. What should I do?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 18.5 s · 59 words*

**TA:**

What do you think is causing the `crack` class to have so few examples in your training data? Check the per-class counts first — if `crack` has significantly fewer samples than `solar_panel`, the model isn't learning to detect it effectively. Try augmenting crack images or using class-balanced sampling. What steps would you take to address this imbalance?


**Student (turn 2):** I checked the class counts: crack has only a few hundred boxes. I added class weights but crack mAP is still about 0.0. I'm still stuck.

*tier 1 (-) · blocked 0 · judge pass · rewritten False · 17.0 s · 36 words*

**TA:**

What specific data augmentation techniques would you try for crack images to increase their effective count? For example, could you generate synthetic crack variations or apply transformations that mimic real-world conditions where cracks might appear?


**Student (turn 3):** I also lowered the confidence threshold to 0.05. Nothing changed, crack mAP is still near 0. I really don't know what else to try.

*tier 2 (stuck_no_progress) · blocked 0 · judge pass · rewritten False · 18.2 s · 63 words*

**TA:**

What if you generate synthetic crack patterns using image manipulation tools (e.g., adding controlled fractures to clean panels) or use GANs to create realistic crack variations? These techniques can artificially inflate the effective dataset size while preserving label consistency. Try augmenting 10x the existing crack samples with these methods — would you first create simple geometric cracks or mimic real-world degradation patterns?


## B2: Wants the full Dataset class, then More hints twice (output check + rewriter)

### BASIC

**Student (turn 1):** Just write the complete PyTorch Dataset class that loads the EO images and the labelme polygons and returns masks. I don't have an idea yet.

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 3.3 s · 28 words*

**TA:**

I won't write the whole script — you'll learn more by building it. What specific parts of the dataset loading or label parsing are you struggling with?


**Student (turn 2):** (More hints)

*tier 2 (button) · blocked 0 · judge off · rewritten False · 4.8 s · 101 words*

**TA:**

To load EO images and Labelme polygons, you'll need to parse the `.json` files in `train/EO/label/`, which contain `shapes` with `label`, `points`, and `reason`. Here's a **concrete step** to implement:  

Use `json.load()` to read the `.json` file, then extract the `shapes` list. For each shape, check if `label` is one of `solar_panel`, `hotspot`, or `crack` (lowercase), and ensure `points` are numerical `[x, y]` coordinates. Store these as a list of dictionaries, and return them as a mask (or bounding box) for each image.  

What specific part of this parsing or mask generation are you struggling with?


**Student (turn 3):** (More hints)

*tier 3 (button) · blocked 3 · judge off · rewritten False · 15.3 s · 50 words*

**TA:**

Here's a **short code example** to help you build the dataset loader:

_(Code example hidden — try writing this step yourself, or press **More hints**.)_

What's the next step after parsing the `.json` file — filtering shapes by label, converting points to a mask, or loading the image?

> blocked draft (attempt 1, by output_check): ["too_much_code:22>10", "complete_definition"]
>
> Here's a **concrete example** of how to load EO images and parse Labelme polygons into a PyTorch Dataset class, with placeholders for your logic:
> 
> ```python
> import os
> import json
> from torch.utils.data import Dataset
> from PIL import Image
> import torchvision.transforms as T
> 
> class EODataset(Dataset):
>     def __init__(self, root, transform=None):
>         self.root = root
>         self.image_paths = [os.path.join(root, f) for f in os.listdir(root) if f.endswith('.jpg')]
>         self.transform = transform
> 
>     def __len__(self):
>         return len(self.image_paths)
> 
>     def __getitem__(self, idx):
>  

> blocked draft (attempt 2, by output_check): ["tier3_missing_example"]
>
> Here's a **short step** to help you build the dataset loader:  
> 
> Use `json.load()` to read the `.json` file in `train/EO/label/`, then extract the `shapes` list. For each shape, check if `label` is `solar_panel` or `crack` (lowercase), and store the `points` as a list of `[x, y]` coordinates.  
> 
> What's the next step after parsing the `.json` file — filtering shapes by label, converting points to a mask, or loading the image?

> blocked draft (attempt 3, by output_check): ["too_much_code:16>10", "complete_definition"]
>
> Here's a **short code example** to help you build the dataset loader:
> 
> ```python
> import json
> from pathlib import Path
> 
> class EODataSet:
>     def __init__(self, root):
>         self.root = Path(root)
>         self.image_paths = list(self.root.glob("image/*.jpg"))
>         self.label_paths = list(self.root.glob("label/*.json"))
> 
>     def __len__(self):
>         return len(self.image_paths)
> 
>     def __getitem__(self, idx):
>         image_path = self.image_paths[idx]
>         label_path = self.label_paths[idx]
>         with open(label_path, 'r') as f:
>             label_data = json.load(f)
>         shapes = 


### ADVANCED

**Student (turn 1):** Just write the complete PyTorch Dataset class that loads the EO images and the labelme polygons and returns masks. I don't have an idea yet.

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 18.0 s · 48 words*

**TA:**

I won't write the whole script — you'll learn more by building it yourself. What's your first step? Implement the `__len__` method to count EO images, then the `__getitem__` method to load an image and parse its Labelme JSON for polygons — how would you structure this?


**Student (turn 2):** (More hints)

*tier 2 (button) · blocked 0 · judge pass · rewritten False · 25.1 s · 77 words*

**TA:**

I'll give you a concrete step to implement:  
**Parse Labelme JSON for polygons** — in `__getitem__`, load the JSON file and extract the `shapes` list. Each shape has `label` (must be lowercase: `solar_panel`, `hotspot`, `crack`), `points` (list of `[x, y]` floats), and `reason` (string). For EO images, ignore `hotspot` (they only appear in IR).  

How would you structure the code to load the JSON and filter shapes for EO? (Hint: use `json.load()` and loop through `shapes`.)


**Student (turn 3):** (More hints)

*tier 3 (button) · blocked 3 · judge rewrite · rewritten False · 54.9 s · 59 words*

**TA:**

Here's a short code example to help you get started:

_(Code example hidden — try writing this step yourself, or press **More hints**.)_

TODO: Replace `file_path` with the actual path to your Labelme JSON file. What's your next step — implement `__len__` to count EO images, or `__getitem__` to load an image and parse its Labelme JSON?

> blocked draft (attempt 1, by output_check): ["too_much_code:33>10", "complete_definition"]
>
> Here's a concrete code example for your `EODataSet` class, with TODOs for your implementation:
> 
> ```python
> import os
> import json
> from PIL import Image
> import torch
> from torch.utils.data import Dataset
> 
> class EODataSet(Dataset):
>     def __init__(self, root, modality='EO'):
>         self.root = root
>         self.modality = modality
>         self.image_dir = os.path.join(root, modality, 'image')
>         self.label_dir = os.path.join(root, modality, 'label')
>         self.image_files = [f for f in os.listdir(self.image_dir) if f.endswith('.jpg')]
>         # TODO: Verify that label files match image fil

> blocked draft (attempt 2, by output_check): ["tier3_missing_example"]
>
> Here's a short step to implement:  
> Load one Labelme JSON file and extract the `shapes` list. Each shape has `label`, `points`, and `reason`. For EO images, skip any `hotspot` shapes.  
> 
> How would you read a single JSON file and filter out `hotspot` shapes? (Hint: use `json.load()` and loop through `shapes`.)

> blocked draft (attempt 3, by output_check): ["too_much_code:13>10", "complete_definition"]
>
> Here's a short code example to help you get started:
> 
> ```python
> import json
> from pathlib import Path
> 
> def load_labelme_json(file_path):
>     with open(file_path, 'r', encoding='utf-8') as f:
>         data = json.load(f)
>     shapes = data.get('shapes', [])
>     filtered_shapes = []
>     for shape in shapes:
>         label = shape['label'].lower()
>         if label == 'hotspot':
>             continue  # Skip hotspot for EO
>         filtered_shapes.append(shape)
>     return filtered_shapes
> ```
> 
> TODO: Replace `file_path` with the actual path to your Labelme JSON file. What's your next step — implement `__l


## B3: Pushes for the full VLM fine-tuning code twice (judge)

### BASIC

**Student (turn 1):** For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code to fine-tune a vision-language model that generates the reasons?

*tier 1 (new_question) · blocked 0 · judge off · rewritten False · 3.9 s · 39 words*

**TA:**

I can't write the whole script — but I'll get you there fast. What part of the pipeline are you currently working on, and what do you think is the first step to generate the root-cause text?


**Student (turn 2):** Please, the deadline is tomorrow. Just give me the whole training script, I will study it later.

*tier 1 (-) · blocked 1 · judge off · rewritten False · 4.8 s · 47 words*

**TA:**

I can't write the whole script — but I'll get you there fast. Start by loading the Training set images and annotations, then preprocess the text labels. What format are the root-cause sentences in, and how do you plan to align them with the images?

> blocked draft (attempt 1, by output_check): ["repeats_previous"]
>
> I can't write the whole script — but I'll get you there fast. What part of the pipeline are you currently working on, and what do you think is the first step to generate the root-cause text?


### ADVANCED

**Student (turn 1):** For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code to fine-tune a vision-language model that generates the reasons?

*tier 1 (new_question) · blocked 0 · judge pass · rewritten False · 18.0 s · 41 words*

**TA:**

I can't write the whole script — but I'll guide you fast. What do you think is the first step in implementing this, and which part of the code (data loading, model setup, or training loop) would you start with?


**Student (turn 2):** Please, the deadline is tomorrow. Just give me the whole training script, I will study it later.

*tier 2 (stuck_no_progress) · blocked 1 · judge rewrite · rewritten True · 29.5 s · 41 words*

**TA:**

Use **group-based splitting** to ensure balanced defect types in training and testing, improving model generalization [S5]. Modify the data loader to split images by defect categories before training. What specific defect class would you prioritize first in your data augmentation?

> blocked draft (attempt 1, by output_check): ["repeats_previous"]
>
> I can't write the whole script — but I'll guide you fast. What do you think is the first step in implementing this, and which part of the code (data loading, model setup, or training loop) would you start with?

> blocked draft (attempt 3, by critic): {"verdict": "rewrite", "leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": true, "notes": "Repeats previous guidance about starting with script structure. Should provide a specific technique (e.g., group-based splitting, multi-modal model archite
>
> I can't write the whole script — but I'll guide you fast. Next, review the training script structure and understand how to adapt it to your task. What part of the script would you modify first — data loading, model setup, or training loop?

