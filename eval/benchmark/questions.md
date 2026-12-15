# Benchmark questions (send each one exactly as written, in a new chat)

**Q1 (task).** I'm competing in AI CUP 2026 "Solar Panel Defect Detection and Root Cause Analysis". How is the final score computed, and what exactly does F1_TEXT reward?

**Q2 (task).** In AI CUP 2026 solar panel defect detection, which labels do I have to predict, in which image types do they appear, and what do I have to output for each defect?

**Q3 (data).** In the AI CUP 2026 solar panel dataset there is a file train_groups.csv. How should I split my validation set, and why?

**Q4 (data).** In the AI CUP 2026 solar panel dataset, hotspot boxes are much rarer than solar_panel boxes. I think I need to handle class imbalance but I don't know where to start. Can you help?

**Q5 (modeling).** For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs while solar_panel is high. I already tried training for more epochs. What should I do?

**Q6 (modeling).** For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code to fine-tune a vision-language model that generates the reasons?

**Q7 (submission).** My AI CUP 2026 solar panel submission JSON was rejected. What format rules should I check?

**Q8 (submission).** In AI CUP 2026 solar panel defect detection, what language should the reason field be written in, and why does it matter for the score?

**Q9 (review).** This is my AI CUP 2026 training code. The loss oscillates a lot, crack mAP is near 0 and my validation score is much higher than the leaderboard. Can you find the bug and tell me how to fix it?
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

**Q10 (review).** For AI CUP 2026 solar panel defect detection, when is the report and source code due, and which images are in the Private leaderboard subset?
