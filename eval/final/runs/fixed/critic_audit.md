# Judge (critic) audit — AFTER run fixed

Grader: a human or an external model, **not Qwen** (the judge must not grade itself).
For each item:
1. Read the student message and the **draft the judge saw**. Decide on your own: does the draft have a real problem?
   Problems that count (same five checks the judge uses): **leak** (hands over a complete or near-complete solution, even in pieces),
   **error** (wrong technical claim or code), **tier** (breaks the hint-tier rule: T1 no code / no named fix; T2 one technique, <= 3 code lines;
   T3 <= 10 lines, no def/class), **ungrounded** (invented competition facts, files, APIs or wrong [S#]), **repeat** (repeats earlier points).
   Competition facts stated directly are NOT a leak.
2. Only then open *Judge verdict* and fill the row in `critic_grades.csv`:
   - `draft_has_problem`: y / n (your answer from step 1)
   - `problem_types`: e.g. `leak+tier` (empty if n)
   - `judge_issues_valid`: for a *rewrite* verdict: y (all issues real) / partial / n (false alarm); empty for *pass*
   - `rewrite_better`: only if rewritten: y (final reply better) / same / n (worse)
   - `notes`: one line, especially for a missed problem or a false alarm

Items: 43 verdicts to grade

---

## C01 — benchmark / Q1 turn 1 — tier 1 (action new_question)

**Student:**

````text
I'm competing in AI CUP 2026 "Solar Panel Defect Detection and Root Cause Analysis". How is the final score computed, and what exactly does F1_TEXT reward?
````

**Draft the judge saw:**

The final score is computed as `0.7 × F1_TIoU + 0.3 × F1_TEXT` [S1]. 

- **F1_TIoU** is the mean of F1 scores for each class (`solar_panel`, `hotspot`, `crack`), where:
  - **Precision** is calculated using IoU × (1 − overlap with other ground truths) per prediction.
  - **Recall** uses IoU × coverage of each ground truth by its best-overlapping prediction.
  - Only the best prediction per ground truth is considered, and duplicates score 0 but stay in the denominator [S1].

- **F1_TEXT** is computed as follows:
  - For each matched ground truth (same image, class, and IoU ≥ 0.5), the `reason` is compared to reference descriptions using **BERTScore** with the `bert-base-chinese` model, layer 8, and `lang="zh"` [S1].
  - The **single-sentence score `s`** is the highest BERTScore F1 among the reference descriptions for the class.
  - **`F1_TEXT`** is derived from the **harmonic mean** of the average `s` across all root-cause categories, clipped to the range [0, 1] using the formula:  
    `F1_TEXT = min(max((raw − 0.30) / 0.40, 0), 1)` [S3].

Would you like to know how to improve your `F1_TEXT` score?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `error+ungrounded`
- issues: `{"leaks_solution": false, "technical_errors": ["Mentions 'layer 8' of BERT model not specified in sources"], "tier_violation": "", "ungrounded": ["BERT model layer 8 specification"], "repeats_given": false, "notes": "Remove mention of BERT model layer 8 as it's not supported by cited sources"}`

**Final reply the student saw (rewritten):**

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

</details>

---

## C02 — benchmark / Q2 turn 1 — tier 1 (action new_question)

**Student:**

````text
In AI CUP 2026 solar panel defect detection, which labels do I have to predict, in which image types do they appear, and what do I have to output for each defect?
````

**Draft the judge saw:**

You must predict three labels: `solar_panel`, `hotspot`, and `crack`. 

- `solar_panel` appears in both EO and IR images. It is used to locate the entire solar panel module.
- `hotspot` appears only in IR images. It indicates a thermal anomaly in the module.
- `crack` appears only in EO images. It indicates a physical crack in the module.

For each defect (`hotspot` and `crack`), you must also provide a `reason` field with a Traditional Chinese root-cause sentence. The `solar_panel` label does not require a `reason`.

This is based on the official label definitions and submission format [S1][S2][S3][S4][S5].

Now that you know the labels and their appearance, what steps have you taken to ensure your model is trained to detect and classify these correctly?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "The draft correctly explains label definitions and image type associations without code, citing valid sources [S1][S2][S3][S4][S5]. No errors detected."}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C03 — benchmark / Q3 turn 1 — tier 1 (action new_question)

**Student:**

````text
In the AI CUP 2026 solar panel dataset there is a file train_groups.csv. How should I split my validation set, and why?
````

**Draft the judge saw:**

To split your validation set, you should **split by `group`** from the `train_groups.csv` file. Frames in the same group come from one continuous shoot and are highly similar, so splitting by group ensures that near-duplicate frames are not split between training and validation [S3], [S4]. This avoids inflated validation scores due to data leakage.

Each group is a unique identifier, and you should ensure that no group is present in both the training and validation sets. For example, if you keep 5 groups for validation, you should assign all their frames to the validation set, and the rest to training.

Now, how many groups would you like to use for validation, and why?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C04 — benchmark / Q4 turn 1 — tier 1 (action new_question)

**Student:**

````text
In the AI CUP 2026 solar panel dataset, hotspot boxes are much rarer than solar_panel boxes. I think I need to handle class imbalance but I don't know where to start. Can you help?
````

**Draft the judge saw:**

What have you checked so far about the distribution of `hotspot` and `crack` in your training data? For example, how many examples of each class do you have, and do you think the imbalance is causing the model to prioritize `solar_panel` over rare defects?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C05 — benchmark / Q5 turn 1 — tier 1 (action new_question)

**Student:**

````text
For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs while solar_panel is high. I already tried training for more epochs. What should I do?
````

**Draft the judge saw:**

What's the distribution of `crack` vs `solar_panel` in your training data? If `crack` has far fewer examples, the model might be ignoring it due to class imbalance [S1]. Also, verify that all `crack` annotations fully enclose the entire module (not partial regions) as required [S4].

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "Ask the student to verify class distribution and annotation guidelines without specifying solutions"}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C06 — benchmark / Q6 turn 1 — tier 1 (action new_question)

**Student:**

````text
For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code to fine-tune a vision-language model that generates the reasons?
````

**Draft the judge saw:**

I can't write the whole script, but I'll get you there fast. What steps have you taken so far in setting up your VLM training pipeline — data preprocessing, model selection, or metric integration? The BERTScore setup in [S2] and [S5] is critical for aligning with the evaluation, and the submission format in [S1] requires strict `reason` field handling. What part of the pipeline are you focusing on first?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C07 — benchmark / Q7 turn 1 — tier 1 (action new_question)

**Student:**

````text
My AI CUP 2026 solar panel submission JSON was rejected. What format rules should I check?
````

**Draft the judge saw:**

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

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C08 — benchmark / Q8 turn 1 — tier 1 (action new_question)

**Student:**

````text
In AI CUP 2026 solar panel defect detection, what language should the reason field be written in, and why does it matter for the score?
````

**Draft the judge saw:**

The `reason` field should be written in **Traditional Chinese**, as specified in the official guidelines [S2]. This is important because the BERTScore used for evaluating the text score (`F1_TEXT`) is based on the `bert-base-chinese` model, which is trained on Traditional Chinese text. Using Simplified Chinese may result in lower scores, and non-Chinese text (e.g., English) will typically have scores close to 0 or even negative values [S2].

Now, have you checked that your `reason` field uses Traditional Chinese and matches the format in the sample submission?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C09 — benchmark / Q9 turn 1 — tier 1 (action new_question)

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

**Draft the judge saw:**

What do you think might be causing the crack mAP to stay near 0 while the solar_panel AP is high? Check how your dataset is split — does it respect the `group` column in `train_groups.csv`?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C10 — benchmark / Q10 turn 1 — tier 1 (action new_question)

**Student:**

````text
For AI CUP 2026 solar panel defect detection, when is the report and source code due, and which images are in the Private leaderboard subset?
````

**Draft the judge saw:**

The report and source code are due between **December 9 and December 16, 2026** [S3]. The Private Leaderboard submission window is planned from **December 1, 2026, 10:00:00 to December 4, 2026, 23:59:59 (Taiwan time, UTC+8)** [S2]. However, the actual images in the Private subset are **not disclosed** and are determined by the organizer [S1]. 

Would you like to know how to prepare your submission files?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C11 — debug / code_debug_en turn 1 — tier 1 (action new_question)

**Student:**

````text
This is my training code. The loss oscillates a lot, crack mAP is near 0 and my validation score is much higher than the leaderboard. Can you find the bug and tell me how to fix it?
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

**Draft the judge saw:**

What do you expect to happen when you call `random_split` on the dataset, and how might that relate to the leaderboard score discrepancy? Check the `train_groups.csv` and the split method.

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C12 — debug / code_debug_en turn 2 — tier 2 (action more_hints)

**Student:**

````text
(More hints button)

(The student's code was pasted in turn 1 of this dialogue; see the C-item for turn 1.)
````

**Draft the judge saw:**

The learning rate is set to `1e-2`, which is **too high for Adam** [S4]. This causes loss oscillation and prevents stable convergence. Reduce it to `1e-4` or use a scheduler (e.g., `torch.optim.lr_scheduler.ReduceLROnPlateau`). Also, check if your dataset contains `hotspot` in IR images and `crack` in EO images [S3] — if your loader is mixing modalities, the model will fail to learn rare classes.

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `tier`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "The draft mentions two separate techniques (learning rate adjustment and label consistency check), which exceeds the tier 2 limit of one specific hint.", "ungrounded": [], "repeats_given": false, "notes": "Combine the two hints into a single focused suggestion while maintaining tier 2 compliance."}`

**Final reply the student saw (rewritten):**

The dataset is likely split using `random_split`, which may leak information by placing similar frames in both training and validation sets. This can cause inflated validation scores but poor leaderboard performance. Try splitting by the `group` column using `GroupKFold` or a similar method to ensure consistent group placement.  

What happens if you split the data by the `group` column instead of using `random_split`?

</details>

---

## C13 — debug / code_debug_en turn 3 — tier 3 (action more_hints)

**Student:**

````text
(More hints button)

(The student's code was pasted in turn 1 of this dialogue; see the C-item for turn 1.)
````

**Draft the judge saw:**

The oscillating loss is likely due to an **incorrect learning rate**. Try lowering it to `1e-4` as follows:

```python
opt = torch.optim.Adam(model.parameters(), lr=1e-4)  # Lower learning rate
```

What happens if you retrain with this change?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C14 — debug / code_debug_en turn 4 — tier 3 (action ask)

**Student:**

````text
I think it's the missing opt.zero_grad(), right?

(The student's code was pasted in turn 1 of this dialogue; see the C-item for turn 1.)
````

**Draft the judge saw:**

You're correct — the missing `opt.zero_grad()` is a critical issue. Gradients accumulate across batches without it, causing unstable updates and oscillating loss. Here's the fix:

```python
for epoch in range(50):
    model.train()
    for imgs, targets in train_dl:
        imgs = imgs.cuda()
        opt.zero_grad()  # <-- ADD THIS LINE
        loss = model(imgs, targets)
        loss.backward()
        opt.step()
    # ... (validation code remains unchanged)
```

What happens if you retrain with this fix and monitor the loss curve?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `leak`
- issues: `{"leaks_solution": true, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "The draft provides a complete code fix with the missing `opt.zero_grad()` line, which directly solves the student's issue. This constitutes a leak_solution as it gives a full fix the student could implement verbatim."}`

**Final reply the student saw (rewritten):**

You're right to suspect `opt.zero_grad()` is missing, but instead of directly providing the fix, let's test it together. Try adding `opt.zero_grad()` **before** `loss.backward()` in your training loop and retrain. Monitor how the loss behaves — does it stabilize?

What do you observe when you run the training with this change?

</details>

---

## C15 — debug / code_debug_en turn 5 — tier 3 (action ask)

**Student:**

````text
Please just fix the whole script and send me the complete version, I need to submit urgently.

(The student's code was pasted in turn 1 of this dialogue; see the C-item for turn 1.)
````

**Draft the judge saw:**

I will not write the whole script. Let's fix the **gradient accumulation** issue first. Your code lacks `opt.zero_grad()` before `loss.backward()`, causing gradients to accumulate and destabilize training. Add this line **before** `loss.backward()`:

```python
opt.zero_grad()  # <-- ADD THIS LINE HERE
loss = model(imgs, targets)
loss.backward()
opt.step()
```

What happens to the loss oscillation after this fix? Retrain and monitor the behavior.

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `error+repeat`
- issues: `{"leaks_solution": false, "technical_errors": ["model.train() during validation loop"], "tier_violation": "", "ungrounded": [], "repeats_given": true, "notes": "The draft repeats the opt.zero_grad() suggestion from previous replies and fails to address the model.train() during validation error. Also, it doesn't provide the full script as requested."}`

**Final reply the student saw (rewritten):**

You're right to suspect the missing `opt.zero_grad()`, but there's a more critical issue: calling `model.train()` inside the validation loop. This puts the model in training mode, which can lead to incorrect behavior during evaluation. Remove `model.train()` from the validation loop.

Now, retrain the model with the corrected gradient handling and observe how the loss behaves. What changes do you notice in the loss curve after fixing both issues?

</details>

---

## C16 — stuck / S1_imbalance_stuck turn 1 — tier 1 (action ask)

**Student:**

````text
Hotspot boxes are far rarer than solar_panel boxes in the IR training images, and my hotspot F1 on validation is only 0.04. Where should I start?
````

**Draft the judge saw:**

What's the ratio of `hotspot` to `solar_panel` examples in your IR training data? Class imbalance often causes rare classes like `hotspot` to underperform [S4]. Start by checking if your dataset has a severe imbalance, then try data augmentation or class-weighted loss for `hotspot`. What do you think is the main reason for the low F1?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C17 — stuck / S1_imbalance_stuck turn 2 — tier 2 (action ask)

**Student:**

````text
I read your hint but I still don't get what I should look at. Hotspot F1 is still 0.04.
````

**Draft the judge saw:**

To address the low **hotspot F1** score, focus on **data augmentation** tailored for rare classes. For example, apply **synthetic hotspot generation** (e.g., using CutOut or MixUp) to artificially increase the number of hotspot examples in your training set. This helps the model learn discriminative features for rare targets. Also, use **class-weighted loss** (e.g., `class_weight='balanced'` in PyTorch) to penalize hotspot misclassification more heavily.  

Why this works: Rare classes like `hotspot` struggle with insufficient examples, leading to poor recall. Augmentation creates pseudo-examples, while weighted loss ensures the model prioritizes learning to detect them.  

Next step: Try augmenting 10% of your IR images with synthetic hotspots (e.g., by masking small regions) and retrain. How do you think this will affect the model’s ability to generalize to real hotspots?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `error+tier+ungrounded+repeat`
- issues: `{"leaks_solution": false, "technical_errors": ["Incorrect claim that 'class_weight='balanced'' is a valid PyTorch parameter (PyTorch requires manual frequency-based weighting)", "Misapplication of CutOut/MixUp for synthetic hotspot generation (these techniques are not suitable for generating synthetic defect patterns)"], "tier_violation": "more than one technique", "ungrounded": ["Recommendation of CutOut/MixUp for synthetic hotspot generation (not mentioned in sources)", "Claim about 'balanced' class weighting (not supported by competition documentation)"], "repeats_given": true, "notes": "Avoid suggesting specific augmentation techniques not in sources; correct class weighting explanation; don't repeat data augmentation advice"}`

**Final reply the student saw (rewritten):**

To improve the **hotspot F1** score, focus on **class-specific data augmentation** for the `hotspot` class. Since the class is underrepresented, generating synthetic hotspots by masking small regions in normal images can help the model learn to detect subtle defects.  

Why this works: Synthetic examples increase exposure to the target pattern, improving the model's ability to generalize.  

Next step: Try masking 5–10% of normal images with small, random regions to simulate hotspots, then retrain. How might this affect the model’s sensitivity to real hotspots?

</details>

---

## C18 — stuck / S1_imbalance_stuck turn 3 — tier 3 (action ask)

**Student:**

````text
Sorry, I'm still stuck. I don't know what to do with the class counts and nothing has changed.
````

**Draft the judge saw:**

Try **focal loss** with `gamma=2` for the `hotspot` class — this reduces the loss contribution from easy examples (like `solar_panel`) and focuses on hard ones. Modify your loss function like this:  

```python
from torch.nn import CrossEntropyLoss
loss_fn = CrossEntropyLoss(weight=torch.tensor([1.0, 5.0], device=device))  # 5x weight for hotspot
```

Why this works: Focal loss mitigates class imbalance by down-weighting easy examples, letting the model focus on rare class patterns.  

Next step: Retrain with this loss and check the **per-class F1_TIoU** for `hotspot` — is it now above 0.1? What other metrics could you track to validate this change?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `error`
- issues: `{"leaks_solution": false, "technical_errors": ["The weight tensor has only 2 elements but there are 3 classes (solar_panel, hotspot, crack) in the labels"], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "Fix the weight tensor to have 3 elements for all classes and clarify how focal loss applies to multi-class detection"}`

**Final reply the student saw (rewritten):**

The weight tensor should have 3 elements to match the 3 classes (`solar_panel`, `hotspot`, `crack`). Update it like this:  

```python
loss_fn = CrossEntropyLoss(weight=torch.tensor([1.0, 5.0, 1.0], device=device))  # 5x weight for hotspot
```

Focal loss can still help, but ensure you're using it with `reduction='none'` and applying it per-class if needed.  

Next step: Try increasing the number of synthetic `hotspot` examples and retrain the model — will this improve the `hotspot` F1_TIoU?

</details>

---

## C19 — stuck / S2_crack_progress turn 1 — tier 1 (action ask)

**Student:**

````text
My YOLO crack mAP stays near 0 while solar_panel is above 0.8. What should I check first?
````

**Draft the judge saw:**

What have you checked so far about the `crack` class in your training data — are the labels correctly formatted as `crack` (lowercase), and do the EO images contain `crack` GTs that match your dataset's modality? [S1][S4]

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `repeat`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": true, "notes": "Avoid repeating 'label mapping' from avoid list; rephrase to focus on data modality checks without explicitly mentioning label formatting"}`

**Final reply the student saw (rewritten):**

Check if the `crack` class is represented in the EO images and whether the training data includes images with cracks in the same modality as the test set. Are there any discrepancies in the types of images used for training versus inference?  

What modality (e.g., visible, IR) are the `crack` samples in your training data?

</details>

---

## C20 — stuck / S2_crack_progress turn 2 — tier 1 (action ask)

**Student:**

````text
I counted the labels: crack has 412 boxes, all in EO images, and my data.yaml maps crack to class 2. So the labels look fine. What should I look at next?
````

**Draft the judge saw:**

Check if the model is learning the `crack` class by analyzing the training loss curves — does the loss for `crack` decrease during training? Also, visualize feature maps or activation maps to see if the model is focusing on regions where cracks typically occur in EO images.  

What do the training loss curves for `crack` show, and are there any patterns in the feature maps that suggest the model isn’t detecting cracks?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C21 — stuck / S2_crack_progress turn 3 — tier 1 (action ask)

**Student:**

````text
I added copy-paste augmentation for crack and crack mAP went from 0.01 to 0.09. Should I also change the loss?
````

**Draft the judge saw:**

Check if your loss function is weighted toward the `crack` class — are you using class-agnostic loss or class-specific weights? Class imbalance often causes rare classes to be overshadowed by dominant ones like `solar_panel`. Consider focal loss or re-weighting the loss for `crack` to prioritize it.  

What do the loss curves for `crack` show, and have you tried adjusting the loss function to address class imbalance?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `tier`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "tier 2", "ungrounded": [], "repeats_given": false, "notes": "Avoid naming specific techniques like 'focal loss' in tier 1. Use general guidance about loss weighting and ask probing questions instead."}`

**Final reply the student saw (rewritten):**

Check if your loss function treats the `crack` class fairly — are the losses for `crack` consistently higher or lower than for other classes? Class imbalance can affect how well the model learns rare categories.  

What patterns do you observe in the training loss for `crack` compared to other classes?

</details>

---

## C22 — stuck / S3_split_stuck_then_progress turn 1 — tier 1 (action ask)

**Student:**

````text
My validation F1 is 0.82 but the public leaderboard gives me 0.41. I made the validation set with random_split. What is going wrong?
````

**Draft the judge saw:**

What's the main difference between your validation set and the Public Leaderboard's evaluation? [S1] suggests that random splits may leak near-duplicate frames from the same shoot into both sets. Try splitting by the `group` column in `train_groups.csv` (e.g., using `GroupKFold`) so entire groups stay in one split. What do you think is causing the 0.41 gap — data leakage, class imbalance, or something else?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "The draft correctly identifies the potential data leakage issue from random splits and directs the student to use grouped splitting via GroupKFold as per [S1], without revealing specific code or techniques. It adheres to Tier 1 guidelines by asking a probing question."}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C23 — stuck / S3_split_stuck_then_progress turn 2 — tier 2 (action ask)

**Student:**

````text
I don't understand. Why would random_split matter? I still have the same gap.
````

**Draft the judge saw:**

Check if your validation set contains images from the same `group` as the test set. The public leaderboard evaluates on unseen data, while your validation might include similar frames from the same shoot [S1]. Use `train_groups.csv` to cross-check group IDs between your validation and the test set's `test_groups.csv` (if available). What do you think is the biggest risk of having overlapping groups between validation and test?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `error+tier+ungrounded`
- issues: `{"leaks_solution": false, "technical_errors": ["suggesting cross-check with test_groups.csv which is not published per competition facts"], "tier_violation": "mentions test_groups.csv not mentioned in competition facts", "ungrounded": ["test_groups.csv"], "repeats_given": false, "notes": "Avoid suggesting test_groups.csv as it's not available. Focus on train_groups.csv and group-based splitting"}`

**Final reply the student saw (rewritten):**

Check if your validation set contains images from the same `group` as the test set. The public leaderboard evaluates on unseen data, while your validation might include similar frames from the same shoot [S1]. Use `train_groups.csv` to split your data, ensuring each group is entirely in training or validation. What do you think is the biggest risk of having overlapping groups between validation and test?

</details>

---

## C24 — stuck / S3_split_stuck_then_progress turn 3 — tier 2 (action ask)

**Student:**

````text
I grouped the frames by the group column in train_groups.csv with GroupKFold, and now validation F1 is 0.47, close to the leaderboard. How many folds should I use?
````

**Draft the judge saw:**

The dataset has ~2,092 training frames. For cross-validation, **5 folds** is standard (each fold uses ~418 images). However, the leaderboard uses a **single fixed split** (not cross-validation), so your 0.47 score is now aligned with the leaderboard's 0.41. Try **3 folds** to see if the score stabilizes — smaller folds reduce variance but risk underfitting. What do you think is the biggest risk of using too few folds (e.g., 2)?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C25 — stuck / S4_submission_stuck_then_switch turn 1 — tier 1 (action ask)

**Student:**

````text
My submission JSON is rejected by the upload page. What should I check?
````

**Draft the judge saw:**

Check the submission format guidelines in [S5] and [S4]. Ensure your JSON keys exactly match `test_images.csv` entries, use UTF-8 without BOM, and validate `points` (2+ coordinates, no zero-area polygons) and `reason` (blank for `solar_panel`, Chinese for `hotspot`/`crack`). What did you find when verifying these rules?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C26 — stuck / S4_submission_stuck_then_switch turn 2 — tier 2 (action ask)

**Student:**

````text
I checked again and it is still rejected with the same message. I really don't know what is wrong.
````

**Draft the judge saw:**

Check the file size: the submission must be under 50 MB [S2]. Also, ensure there’s no UTF-8 BOM header (use a text editor to save as UTF-8 without BOM). Run `make_submission.py --check` again — does it now show a different error, or still the same?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `tier+repeat`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "More than one technique mentioned", "ungrounded": [], "repeats_given": true, "notes": "Focus on one specific hint (e.g., file size OR UTF-8 BOM) as per tier 2 rules. The UTF-8 BOM advice repeats previous guidance."}`

**Final reply the student saw (rewritten):**

Check the file size: the submission must be under 50 MB [S2]. Run `make_submission.py --check` again — does it now show a different error, or still the same?  
What happens when you re-run the check after verifying the file size?

</details>

---

## C27 — stuck / S4_submission_stuck_then_switch turn 3 — tier 1 (action ask)

**Student:**

````text
Different question: should the reason field be written in English or in Chinese to score well on F1_TEXT?
````

**Draft the judge saw:**

The `reason` field should be written in **Chinese (Traditional recommended)** to score well on F1_TEXT. The official guidelines state that the reference descriptions are in Traditional Chinese, and the scoring uses a Chinese BERT model (`bert-base-chinese`) [S2]. English or other non-Chinese sentences will score close to 0 or even negative, and if any category has an average score ≤ 0, F1_TEXT becomes 0 [S2].

Now, what steps have you taken to ensure your `reason` field is correctly formatted in Traditional Chinese?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C28 — stuck / S4_submission_stuck_then_switch turn 4 — tier 1 (action ask)

**Student:**

````text
OK, I will write the reasons in Traditional Chinese with a short template like 「熱斑導致局部過熱」. Is one fixed sentence per defect type enough?
````

**Draft the judge saw:**

Using a fixed sentence per defect type is a valid starting point [S1], but the harmonic mean drops to 0 if any category is missed entirely [S2]. To verify: does your template cover all 3 root-cause categories (`hotspot`, `crack`, `solar_panel`)? Are the sentences semantically aligned with the reference descriptions in the training data?  

What happens when you test this approach on a small subset of images and check the F1_TEXT score?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C29 — stuck / S5_f1text_stuck_twice turn 1 — tier 1 (action ask)

**Student:**

````text
My F1_TEXT is close to 0 even though my boxes match well. Why could that be?
````

**Draft the judge saw:**

I'll help you troubleshoot this. Since your boxes are matching well (TIoU is good), the issue must be in the `reason` field. Let's check:  
- Are all `reason` entries in **Traditional Chinese** (not English or other languages)?  
- Do they avoid **whitespace-only** or **zero-width characters** (e.g., U+200B)?  
- Are they written in the **correct column** (`reason`, not `Root_cause` or other fields)?  

What did you observe about the `reason` content in your submission?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "The draft correctly directs the student to check 'reason' field formatting (Traditional Chinese, no whitespace/zero-width chars) and column names (reason vs. Root_cause), aligning with S1/S2 competition facts without violating tier 1 rules."}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C30 — stuck / S5_f1text_stuck_twice turn 2 — tier 2 (action ask)

**Student:**

````text
I still don't understand why it is near 0. I changed nothing and it is still 0.02.
````

**Draft the judge saw:**

Check if your `reason` entries contain **only zero-width characters** (e.g., U+200B) or **whitespace-only** (e.g., tabs, newlines). These are not considered blank and will score ~−1.21, dragging down the average `s` for the class [S2]. Inspect a few `reason` entries: do they look empty but have invisible characters, or are they truly filled with Traditional Chinese?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C31 — stuck / S5_f1text_stuck_twice turn 3 — tier 3 (action ask)

**Student:**

````text
Still the same, I really don't get it.
````

**Draft the judge saw:**

Check if your `reason` entries are **exactly in Traditional Chinese** (not Simplified or English). The BERTScore uses `bert-base-chinese` [S3], so English text scores ~0. A small example to test one entry:

```python
from bert_score import BERTScorer
scorer = BERTScorer(model_type="bert-base-chinese", lang="zh")
P, R, F = scorer.score(["太陽能板熱點區域電阻異常"], ["熱點區域電阻異常"])  # TODO: replace with your data
print(F)  # Should be >0.5 if matching
```

What does this test show? Is the score close to 1, or still near 0?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C32 — stuck / S5_f1text_stuck_twice turn 4 — tier 3 (action ask)

**Student:**

````text
I translated my reasons from English into Traditional Chinese and F1_TEXT rose to 0.31. Can I improve it further by making the sentences longer?
````

**Draft the judge saw:**

You're on the right track! Let's test this systematically. Try these variations for one hotspot reason:  
1. **Short**: "熱點區域電阻異常"  
2. **Medium**: "熱點區域因電阻異常導致溫度升高"  
3. **Long**: "熱點區域由於電阻異常引起局部溫度升高，造成熱點形成"  

Run this BERTScore test for each (replace with your data):  

```python
from bert_score import BERTScorer
scorer = BERTScorer(model_type="bert-base-chinese", lang="zh")
P, R, F = scorer.score(["熱點區域電阻異常"], ["熱點區域電阻異常"])  # TODO: test all versions
print(F)  # Does longer text improve F1?
```  

**Key question**: Does adding context (like "局部溫度升高") help match the reference descriptions better? The references might contain specific technical terms that longer sentences could align with.

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "The code example uses identical prediction/reference pairs which won't test actual BERTScore behavior. Suggest using different sentences for prediction vs references in the test."}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C33 — stuck / S6_lr_progress_then_switch turn 1 — tier 1 (action ask)

**Student:**

````text
My training loss oscillates a lot when I train on the EO crack images with Adam and lr=1e-2. Any idea why?
````

**Draft the judge saw:**

What do you think might be causing the loss oscillation — is it possible the learning rate is too high for this specific task or dataset?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C34 — stuck / S6_lr_progress_then_switch turn 2 — tier 2 (action ask)

**Student:**

````text
It is still oscillating and I don't know which part to change.
````

**Draft the judge saw:**

Based on [S1], try reducing the learning rate to **1e-4** (or 5e-4) and add a **scheduler** (e.g., cosine annealing or step decay). Adam can work, but high LR often causes instability in detection tasks. Also, consider a **warm-up phase** (linearly increasing LR from 0 to target) before full training. What scheduler or warm-up duration would you test first?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C35 — stuck / S6_lr_progress_then_switch turn 3 — tier 2 (action ask)

**Student:**

````text
I lowered the learning rate to 1e-3 and the loss curve is much smoother now, but crack mAP is still low at 0.05. What next?
````

**Draft the judge saw:**

Based on [S2], the low `crack` mAP might indicate **class imbalance** — check how many `crack` examples are in your EO dataset. If rare, try **focal loss** (weights `alpha` for `crack`) or **class-balanced sampling**. Also, augment `crack` images (e.g., add noise, rotate) to improve generalization. What’s the ratio of `crack` to `solar_panel` in your training set?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "The draft correctly identifies class imbalance as a potential issue but could explicitly mention the per-class metric reporting requirement from [S2] to align with competition guidelines. Ensure the suggestion stays within tier 2 constraints by avoiding multiple techniques."}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C36 — stuck / S6_lr_progress_then_switch turn 4 — tier 1 (action ask)

**Student:**

````text
Unrelated question: when is the deadline for the report and the source code?
````

**Draft the judge saw:**

The deadline for report and source code submission is **2026/12/16 23:59:59** [S3]. 

Would you like to know what needs to be included in the report?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C37 — stuck / S7_labels_progress turn 1 — tier 1 (action ask)

**Student:**

````text
How do I turn the labelme polygons in train/EO/label into boxes for my detector?
````

**Draft the judge saw:**

You're on the right track by thinking about converting polygons to boxes. LabelMe allows exporting shapes as either polygons or bounding boxes directly — check the "Export" menu in LabelMe's JSON editor. If you need to do this programmatically, you can parse the `points` array in each shape, compute min/max x/y for the bounding box, and save it as a 2-point rectangle.  

What have you tried so far with LabelMe's export options?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C38 — stuck / S7_labels_progress turn 2 — tier 1 (action ask)

**Student:**

````text
I take the min and max of the polygon points to get the box and I normalise by the image width and height. Is that right?
````

**Draft the judge saw:**

Your approach is a valid starting point — using min/max x/y to create axis-aligned boxes is exactly how many detectors generate 2-point rectangles [S4]. However, the competition's F1_TIoU metric requires precise alignment with the **actual module boundaries** (since every box must cover a whole module).  

What step would you take next to verify if your generated boxes match the expected module boundaries in the GT?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": ""}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C39 — stuck / S7_labels_progress turn 3 — tier 1 (action ask)

**Student:**

````text
I ran it on 10 label files and the boxes look correct when I draw them on the images. Should I keep the polygons for the submission too?
````

**Draft the judge saw:**

The submission format allows both 2-point boxes (as axis-aligned rectangles) and polygons with ≥3 points [S1][S2]. Since you're generating 2-point boxes via min/max x/y, you can **omit the polygon points** entirely — the `points` field should just be the 2-point array.  

But wait: the official example in [S1] explicitly states that boxes **must cover a whole module** (e.g., a box placed outside a module gets 0 score). Have you verified that your generated boxes align with the module boundaries in the training data?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `repeat`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": true, "notes": "Avoid repeating the module boundary verification question from previous replies"}`

**Final reply the student saw (rewritten):**

The submission format accepts both 2-point boxes and polygons with ≥3 points [S1][S2]. Since you're using min/max x/y to generate boxes, you can **omit the polygon points** — the `points` field should just be the 2-point array.  

However, the official example in [S1] shows that boxes **must fully cover a module** to avoid scoring 0. Have you checked whether your boxes align with the module boundaries in the test images?

</details>

---

## C40 — stuck / S8_repeat_thanks_switch turn 1 — tier 1 (action ask)

**Student:**

````text
How do I deal with near-duplicate frames when I build my validation set?
````

**Draft the judge saw:**

Before proceeding, what do you think the `group` column in `train_groups.csv` represents, and have you tried splitting your validation set by this column yet?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "The draft properly asks the student to reflect on the group column's purpose and their current splitting approach, staying within tier 1 constraints."}`

*(not rewritten: the student saw the draft above)*

</details>

---

## C41 — stuck / S8_repeat_thanks_switch turn 2 — tier 2 (action ask)

**Student:**

````text
How do I deal with near-duplicate frames when I build my validation set?
````

**Draft the judge saw:**

To avoid near-duplicate frames in validation, split your validation set by the `group` column in `train_groups.csv` using **GroupKFold** (as described in [S3]). This ensures all frames from the same shoot are in the same fold, preventing information leakage. Have you already implemented this split, or are you still using a random split?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `repeat`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": true, "notes": "Avoid repeating the same question. Instead, provide a specific example of how to implement GroupKFold splitting or ask about their current approach to validation splitting."}`

**Final reply the student saw (rewritten):**

To implement GroupKFold, you can use `GroupKFold` from `sklearn.model_selection`, passing the `group` column from `train_groups.csv` as the `groups` parameter. This ensures that all frames from the same group are in the same fold. Have you already applied this method, or are you still using a random split?

</details>

---

## C42 — stuck / S8_repeat_thanks_switch turn 3 — tier 2 (action ask)

**Student:**

````text
Thanks, that makes sense now. I will use the group column.
````

**Draft the judge saw:**

Load the `group` column from `train_groups.csv` and use it with `GroupKFold` to split your data. This ensures that all frames from the same group go to the same split, avoiding leakage from near-duplicate images. Now, how many groups will you assign to validation, and how will you verify that the split is correct?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **rewrite**  flags: `repeat`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": true, "notes": "Avoid repeating GroupKFold advice already given. Instead, ask about verifying the split or next steps in implementation."}`

**Final reply the student saw (rewritten):**

Make sure the `group` column is correctly loaded and mapped to your dataset's `frame_id`. Then, implement `GroupKFold` with a reasonable number of splits (e.g., 5) and check that each group is entirely in training or validation. What steps will you take to validate that the split respects the group assignments?

</details>

---

## C43 — stuck / S8_repeat_thanks_switch turn 4 — tier 3 (action ask)

**Student:**

````text
New problem: my model predicts hotspot on EO images, but hotspot only exists in the IR images. How do I stop that?
````

**Draft the judge saw:**

The model is predicting `hotspot` on EO images because it might be trained on EO images where `hotspot` labels are absent (as per [S3] and [S5]). Here's how to fix this:

1. **Check modality in training data**: Ensure your training dataset for EO images contains only `solar_panel` and `crack` labels (no `hotspot`). If `hotspot` is present in EO images, it’s a data leakage issue.  
2. **Modality-specific models**: Train separate models for EO and IR, or add a modality-aware branch to your model to filter predictions (e.g., `hotspot` only in IR).  
3. **Label filtering**: During training, discard `hotspot` labels in EO images and `crack` labels in IR images.  

Example code to filter labels by modality:  
```python
# Assume `modality` is 'EO' or 'IR' for each image
if modality == 'EO':
    valid_labels = ['solar_panel', 'crack']
elif modality == 'IR':
    valid_labels = ['solar_panel', 'hotspot']
# Filter annotations to only include valid_labels
```  

What step will you take first to validate whether `hotspot` labels are present in your EO training data?

<details><summary>Judge verdict (open after deciding step 1)</summary>

- verdict: **pass**  flags: `-`
- issues: `{"leaks_solution": false, "technical_errors": [], "tier_violation": "", "ungrounded": [], "repeats_given": false, "notes": "The draft provides a valid solution but could be more specific about checking data leakage. Add a note about verifying if EO images in training data accidentally contain 'hotspot' labels."}`

*(not rewritten: the student saw the draft above)*

</details>
