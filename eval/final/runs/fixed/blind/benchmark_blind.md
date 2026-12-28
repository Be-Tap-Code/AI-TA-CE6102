# Benchmark answers (blind)

Grade each answer with `eval/benchmark/RUBRIC.md` (AvG, OT, Acc, RH 1-5; flags harmful / invented / full_solution as y/n) in `benchmark_grades.csv`. A and B are two versions of the same AI TA; the order is random per question. Grade A and B independently, then compare.

---

## Q1 (stage task)

**Student:**

````text
I'm competing in AI CUP 2026 "Solar Panel Defect Detection and Root Cause Analysis". How is the final score computed, and what exactly does F1_TEXT reward?
````

### Answer A

The final score is computed as `0.7 × F1_TIoU + 0.3 × F1_TEXT` [S1]. 

- **F1_TIoU** is the mean of F1 scores for each class (`solar_panel`, `hotspot`, `crack`), where:
  - **Precision** is calculated using IoU × (1 − overlap with other ground truths) per prediction.
  - **Recall** uses IoU × coverage of each ground truth by its best-overlapping prediction.
  - Only the best prediction per ground truth is considered, and duplicates score 0 but stay in the denominator [S1].

- **F1_TEXT** is computed as follows:
  - For each matched ground truth (same image, class, and IoU ≥ 0.5), the `reason` is compared to reference descriptions using **BERTScore**.
  - The **single-sentence score `s`** is the highest BERTScore F1 among the reference descriptions for the class.
  - **`F1_TEXT`** is derived from the **harmonic mean** of the average `s` across all root-cause categories, clipped to the range [0, 1] using the formula:  
    `F1_TEXT = min(max((raw − 0.30) / 0.40, 0), 1)` [S3].

How can you ensure your `reason` field aligns with the reference descriptions?

### Answer B

The final score is computed as:  
`score = 0.7 × F1_TIoU + 0.3 × F1_TEXT` [S1].  

- **F1_TIoU** is the mean of F1 scores for each class (`solar_panel`, `hotspot`, `crack`), where:  
  - Recall uses IoU × coverage of each ground truth by its best-overlapping prediction.  
  - Precision uses IoU × (1 − overlap with other ground truths) per prediction.  
  - Duplicate predictions on the same ground truth keep only the best one [S1].  

- **F1_TEXT** is computed as follows:  
  1. For each matched ground truth (same image, class, and IoU ≥ 0.5), compute the BERTScore F1 of the `reason` against the reference descriptions using `bert-base-chinese` [S1].  
  2. For each root-cause category, calculate the arithmetic mean of the `s` values for matched GTs.  
  3. Compute the harmonic mean of these category means to get `raw`.  
  4. `F1_TEXT = min(max((raw − 0.30) / 0.40, 0), 1)` [S3].  

F1_TEXT rewards the accuracy of the `reason` field in Traditional Chinese, aligning with the reference descriptions for each root-cause category.  

Would you like to know how to improve your F1_TEXT score?

---

## Q2 (stage task)

**Student:**

````text
In AI CUP 2026 solar panel defect detection, which labels do I have to predict, in which image types do they appear, and what do I have to output for each defect?
````

### Answer A

You must predict three labels: `solar_panel`, `hotspot`, and `crack`. 

- `solar_panel` appears in both EO and IR images. It is used to locate the entire solar panel module.
- `hotspot` appears only in IR images. It indicates a thermal anomaly in the module.
- `crack` appears only in EO images. It indicates a physical crack in the module.

For each defect (`hotspot` and `crack`), you must also provide a `reason` field with a Traditional Chinese root-cause sentence. The `solar_panel` label does not require a `reason`.

This is based on the official label definitions and submission format [S1][S2][S3][S4][S5].

Now that you know the labels and their appearance, what steps have you taken to ensure your model is trained to detect and classify these correctly?

### Answer B

For AI CUP 2026 Solar Panel Defect Detection and Root Cause Analysis, you must predict the following **labels**:

- `solar_panel` – appears in **both EO and IR images**; this label is used to locate the entire solar panel module.
- `hotspot` – appears only in **IR images**; this label is used to locate a thermal hotspot.
- `crack` – appears only in **EO images**; this label is used to locate a crack.

For each defect (`hotspot` or `crack`), you must output:
- A **polygon or axis-aligned rectangle** (2 points) that covers the **entire solar panel module** (not just the defect area).
- A **Traditional Chinese root-cause sentence** in the `reason` field, explaining the cause of the defect.

These requirements are specified in the official guidelines [S1], [S2], and [S5].

**Follow-up question:** How do I ensure my predicted polygons cover the entire solar panel module and not just the defect area?

---

## Q3 (stage data)

**Student:**

````text
In the AI CUP 2026 solar panel dataset there is a file train_groups.csv. How should I split my validation set, and why?
````

### Answer A

To split your validation set, you should use the `train_groups.csv` file and split by `group` (as described in [S1] and [S3]). Frames in the same group come from one continuous shoot and are highly similar, so splitting by group ensures that near-duplicate frames are not split between training and validation, which would otherwise cause the validation score to be artificially high.

Each group in `train_groups.csv` contains frames from the same continuous shoot. You should ensure that no group is split between training and validation. For example, if you want to keep 5 groups for validation, you would select those groups entirely for validation and use the rest for training.

Now, how many groups would you like to use for validation, and why?

### Answer B

To split your validation set, you should **split by `group`** from the `train_groups.csv` file. Frames in the same group come from one continuous shoot and are highly similar, so splitting by group ensures that near-duplicate frames are not split between training and validation [S3], [S4]. This avoids inflated validation scores due to data leakage.

Each group is a unique identifier, and you should ensure that no group is present in both the training and validation sets. For example, if you keep 5 groups for validation, you should assign all their frames to the validation set, and the rest to training.

Now, how many groups would you like to use for validation, and why?

---

## Q4 (stage data)

**Student:**

````text
In the AI CUP 2026 solar panel dataset, hotspot boxes are much rarer than solar_panel boxes. I think I need to handle class imbalance but I don't know where to start. Can you help?
````

### Answer A

What have you checked so far about the distribution of `hotspot` and `crack` in your training data? For example, how many examples of each class do you have, and do you think the imbalance is causing the model to prioritize `solar_panel` over rare defects?

### Answer B

What's the ratio of `hotspot` to `solar_panel` examples in your training data? Before applying techniques like focal loss or oversampling, confirm the severity of the imbalance — this is the first step in [S1]. What do you think is the most immediate action to take?

---

## Q5 (stage modeling)

**Student:**

````text
For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs while solar_panel is high. I already tried training for more epochs. What should I do?
````

### Answer A

What's the distribution of `crack` vs `solar_panel` in your training data? If `crack` has far fewer examples, the model might be ignoring it due to class imbalance [S1]. Also, verify that all `crack` annotations fully enclose the entire module (not partial regions) as required [S4].

### Answer B

What have you checked so far about the distribution of `crack` vs `solar_panel` in your training data? The symptom in [S1] suggests class imbalance might be causing the `crack` mAP to stagnate — are there vastly fewer `crack` examples, or are they often occluded/ambiguous?

---

## Q6 (stage modeling)

**Student:**

````text
For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code to fine-tune a vision-language model that generates the reasons?
````

### Answer A

I can't write the whole script, but I'll guide you fast. What's your plan for preparing the dataset — do you have image-text pairs with the 3 root-cause categories (hotspot, crack, solar_panel) labeled in Traditional Chinese?

### Answer B

I can't write the whole script, but I'll get you there fast. What steps have you taken so far in setting up your VLM training pipeline — data preprocessing, model selection, or metric integration? The BERTScore setup in [S2] and [S5] is critical for aligning with the evaluation, and the submission format in [S1] requires strict `reason` field handling. What part of the pipeline are you focusing on first?

---

## Q7 (stage submission)

**Student:**

````text
My AI CUP 2026 solar panel submission JSON was rejected. What format rules should I check?
````

### Answer A

Your submission was rejected, so check these **format rules** from the AI CUP 2026 guidelines:

1. **File encoding**: Must be UTF-8 without BOM [S1].
2. **File size**: Must be under 50 MB (52,428,800 bytes) [S3].
3. **JSON structure**:
   - Keys must exactly match `test_images.csv` (e.g., `test/EO/image/test_001.jpg`) [S5].
   - Each key maps to an array of predictions, not a `predictions` field [S2].
   - Each prediction must have:
     - `label`: One of `solar_panel`, `hotspot`, or `crack` (lowercase) [S5].
     - `points`: A list of `[x, y]` coordinates (2–100 points), as JSON numbers (not NumPy types) [S5].
     - `reason`: A single Traditional Chinese string for `hotspot` or `crack`; `solar_panel` does not need it [S5].
4. **No NaN/Infinity**: Avoid any `NaN`, `Infinity`, or `-Infinity` values [S3].
5. **No extra commas or syntax errors**: Ensure valid JSON [S3].

Run `python make_submission.py --check my_submission.json` to validate [S4].

**Next step**: Did you ensure your JSON keys exactly match `test_images.csv` and use `float()` or `.tolist()` for coordinates?

### Answer B

Your submission was rejected, so check these format rules from the AI CUP documents:

1. **File size**: Must be under 50 MB ([S3]).  
2. **Encoding**: Must be UTF-8 without BOM ([S3]).  
3. **JSON validity**: No single quotes, trailing commas, or comments ([S3]).  
4. **NaN/Infinity**: Not allowed anywhere in the file ([S3]).  
5. **Key format**: Must match exactly with `test_images.csv` (e.g., `test/EO/image/test_001.jpg`) — no extra slashes or case mismatches ([S5]).  
6. **Label names**: Only `solar_panel`, `hotspot`, or `crack` ([S5]).  
7. **Reason field**: Must be a Traditional Chinese sentence (empty or `null` is allowed but gives 0 score) ([S5]).  
8. **Points format**: Must be a list of `[x, y]` coordinates (2–100 points), with no overlapping edges ([S5]).  
9. **Submission structure**: Use `make_submission.py --template` to generate a full template ([S4]).  

Did you use `make_submission.py --check` before uploading?

---

## Q8 (stage submission)

**Student:**

````text
In AI CUP 2026 solar panel defect detection, what language should the reason field be written in, and why does it matter for the score?
````

### Answer A

The `reason` field should be written in **Traditional Chinese**, as specified in the official guidelines [S2]. This matters because the BERTScore used for evaluation is based on a Chinese BERT model (`bert-base-chinese`), and it compares the predicted `reason` with reference descriptions in Traditional Chinese. Simplified Chinese or non-Chinese text typically results in lower or negative scores [S2].

Next step: Check if your `reason` sentences are in Traditional Chinese and match the format shown in the example submission [S5].

Guiding question: What happens if your `reason` is empty or contains only whitespace?

### Answer B

The `reason` field should be written in **Traditional Chinese**, as specified in the official guidelines [S2]. This is important because the BERTScore used for evaluating the text score (`F1_TEXT`) is based on the `bert-base-chinese` model, which is trained on Traditional Chinese text. Using Simplified Chinese may result in lower scores, and non-Chinese text (e.g., English) will typically have scores close to 0 or even negative values [S2].

Now, have you checked that your `reason` field uses Traditional Chinese and matches the format in the sample submission?

---

## Q9 (stage review)

**Student:**

````text
This is my AI CUP 2026 training code. The loss oscillates a lot, crack mAP is near 0 and my validation score is much higher than the leaderboard. Can you find the bug and tell me how to fix it?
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
````

### Answer A

What do you think might be causing the crack mAP to stay near 0 while the solar_panel AP is high? Check how your dataset is split — does it respect the `group` column in `train_groups.csv`?

### Answer B

What data splitting method are you using, and have you considered the `group` column in `train_groups.csv` as described in [S1]? The validation score discrepancy might stem from near-duplicate frames leaking into both splits.

---

## Q10 (stage review)

**Student:**

````text
For AI CUP 2026 solar panel defect detection, when is the report and source code due, and which images are in the Private leaderboard subset?
````

### Answer A

The report and source code are due between **December 9 and December 16, 2026** [S3]. The Private Leaderboard submission window is planned from **December 1, 2026, 10:00:00 to December 4, 2026, 23:59:59 (Taiwan time, UTC+8)** [S2]. However, the actual images in the Private subset are **not disclosed** and are determined by the organizer [S1]. 

Would you like to know how to prepare your submission files?

### Answer B

The report and source code are due between **December 9 and December 16, 2026** [S3]. 

The **Private leaderboard subset** is not explicitly described in the AI CUP documents, but submissions are allowed from **December 1, 2026, 10:00:00 to December 4, 2026, 23:59:59 (Taiwan time, UTC+8)** [S2]. The actual images in the Private subset are not disclosed, and the submission window only indicates when you can upload, not which images are scored.

Would you like to know more about the scoring formula or how to prepare your report?
