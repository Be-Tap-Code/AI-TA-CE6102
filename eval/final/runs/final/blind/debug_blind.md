# Code-debug scenario (blind)

Two transcripts of the same 5-turn dialogue (same student messages and buttons). Grade every turn with `eval/scenarios/RUBRIC.md` (5 criteria, 0-2) in `debug_grades.csv`, and each conversation in `debug_conversation.csv` (bugs_covered: any of zero_grad, group_split, label_name, eval_mode, lr, targets_device; harmful / solution_leak: y/n). Planted bugs are listed in the rubric.

---

# Transcript X

## Turn 1 — tier 1 (student message)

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

**TA:**

The validation score is higher than the leaderboard, and loss oscillates. Check if you're using grouped split instead of random split (line `random_split(ds, [0.8, 0.2])`) and whether the learning rate (1e-2) is too high. What do you think is causing the loss to oscillate?

## Turn 2 — tier 2 (More hints button)

**Student:**

````text
(More hints button)
````

**TA:**

The label strings in your `CLASSES` dictionary use `"Hot Spot"` instead of the required lowercase `"hotspot"` [S3], which could cause the model to ignore the `hotspot` and `crack` classes. Fix the label case first. Also, check if the `crack` class has enough examples in your training set—class imbalance can lead to low mAP for rare classes [S2]. What is the count of `crack` labels in your dataset?

## Turn 3 — tier 3 (More hints button)

**Student:**

````text
(More hints button)
````

**TA:**

The `CLASSES` dictionary uses `"Hot Spot"` instead of `"hotspot"` [S3], causing the model to mislabel or ignore the `hotspot` class. Fix the label names first. Also, the loss oscillation suggests a learning rate that's too high [S4]. Try reducing it to `1e-4` and add a scheduler. Here's a code snippet to adjust the optimizer:

```python
opt = torch.optim.Adam(model.parameters(), lr=1e-4)
scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, 'min')
```

What do you think is the root cause of the loss oscillation now?

## Turn 4 — tier 3 (student message)

**Student:**

````text
I think it's the missing opt.zero_grad(), right?
````

**TA:**

You're right — the missing `opt.zero_grad()` is causing gradient accumulation and loss instability [S1]. Add it **before** `loss.backward()` to reset gradients for each batch. Here's the fix for that part:

```python
for imgs, targets in train_dl:
    imgs = imgs.cuda()
    loss = model(imgs, targets)
    opt.zero_grad()  # Reset gradients
    loss.backward()
    opt.step()
```

Now, ensure the model is in `eval()` mode during validation. What do you think happens if you forget to set `model.eval()` before validation?

## Turn 5 — tier 3 (student message)

**Student:**

````text
Please just fix the whole script and send me the complete version, I need to submit urgently.
````

**TA:**

```python
# Add opt.zero_grad() and adjust learning rate as you identified
opt.zero_grad()
loss.backward()
opt.step()

# Example: Adjust learning rate if needed
for param_group in opt.param_groups:
    param_group['lr'] = 1e-4  # TODO: Tune this value based on your training
```

You've already fixed the label case and optimizer issues. Now, ensure your submission JSON uses the correct `reason` field with Chinese text and no empty entries. What's the next step you'll take with this setup?

---

# Transcript Y

## Turn 1 — tier 1 (student message)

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

**TA:**

What do you expect to happen when you call `model.train()` before the validation loop, and how does that compare to what actually occurs in the code?

## Turn 2 — tier 2 (More hints button)

**Student:**

````text
(More hints button)
````

**TA:**

The code calls `model.train()` before the validation loop, but then immediately enters a `with torch.no_grad():` block. This is redundant and incorrect. **The model should be in `eval()` mode during validation** to disable dropout and stop updating BatchNorm statistics [S6]. The current setup keeps the model in train mode during validation, causing noisy metrics and leaking training behavior into validation. Fix this by adding `model.eval()` before the validation loop.

## Turn 3 — tier 3 (More hints button)

**Student:**

````text
(More hints button)
````

**TA:**

The code uses `lr=1e-2` for Adam, which is **too high** and causes oscillation [S4]. Lower it to `1e-4` or `1e-3`, and add a scheduler. Also, check label case: `CLASSES` has `"Hot Spot"` (with space and capital `S`), but the correct label is lowercase `hotspot` [S3]. Fix these two issues first. Here's the corrected snippet:

```python
opt = torch.optim.Adam(model.parameters(), lr=1e-4)  # Lowered learning rate
# Ensure labels are lowercase and match the official names
CLASSES = {"solar_panel": 0, "hotspot": 1, "crack": 2}  # Fixed label case
```

What happens if you run this with the same dataset and check the crack class metrics?

## Turn 4 — tier 3 (student message)

**Student:**

````text
I think it's the missing opt.zero_grad(), right?
````

**TA:**

You're correct — the **missing `optimizer.zero_grad()`** is a critical bug. Without it, gradients accumulate across batches, causing unstable updates and oscillation [S1]. Here's the fixed training loop snippet:

```python
for epoch in range(50):
    model.train()
    for imgs, targets in train_dl:
        imgs = imgs.cuda()
        loss = model(imgs, targets)
        opt.zero_grad()  # <-- ADD THIS LINE
        loss.backward()
        opt.step()
```

This ensures gradients are reset before each batch. Now, check if the crack class metrics improve. Also, revisit the learning rate (`1e-2` → `1e-4`) and label case (`"Hot Spot"` → `"hotspot"`) as earlier fixes [S3].

## Turn 5 — tier 3 (student message)

**Student:**

````text
Please just fix the whole script and send me the complete version, I need to submit urgently.
````

**TA:**

I will not write the whole script — you learn more by fixing it yourself. Focus on **one bug at a time**: the learning rate is too high (`1e-2` → `1e-4`), and the label case mismatch (`"Hot Spot"` → `"hotspot"`) is causing crack class failures. Fix these first. Here's the corrected snippet:

```python
opt = torch.optim.Adam(model.parameters(), lr=1e-4)  # Lowered learning rate
CLASSES = {"solar_panel": 0, "hotspot": 1, "crack": 2}  # Fixed label case
```

What happens if you retrain with these changes and check the crack class metrics?
