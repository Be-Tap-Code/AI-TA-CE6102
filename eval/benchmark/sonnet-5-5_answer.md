AICUP2026_Registration
\_Rules
Rules
About
I'm competing in AI CUP 2026 "Solar Panel Defect Detection and Root Cause Analysis". How is the final score computed, and what exactly does F1_TEXT reward?

The final score is a weighted sum of two metrics, both on a 0-to-1 scale:

F1 = 0.7 × F1_TIoU + 0.3 × F1_TEXT

F1_TIoU (70%) is defect localization. It compares your predicted polygons against the ground-truth polygons using TIoU (overlap), and it penalizes missed detections, duplicate detections, and excessive detections. It covers Normal and all defect classes.
F1_TEXT (30%) is root cause text quality, computed from the F1 value of BERTScore.

What F1_TEXT rewards

F1_TEXT rewards semantic similarity between your generated root-cause descriptions and the reference answers. BERTScore compares contextual embeddings rather than exact words, so a paraphrase that means the same thing as the reference can score well, while fluent text that says something different will not.

Some details from the competition page that matter in practice:

Only matched defect regions are scored. Root cause text is evaluated only for defect regions that completed instance matching between your predicted polygons and the ground truth. So text quality depends on localization: a perfect description attached to a missed or badly placed polygon earns nothing for the text component.
Edge cases are defined by the official kit. How missed detections, duplicate predictions, unmatched results, and blank text are handled, how multiple reference descriptions are aggregated, and how BERTScore-F1 is normalized all follow the organizer's official evaluation kit. The page also says the language of the root cause text and the BERTScore model settings are announced with that kit. The page doesn't state those specifics, so check the kit (or ask via aicup2026.solardefect@gmail.com) before tuning your text output.

Practical implications

Localization carries more than twice the weight of text, and it also gates the text score, so improving detection usually pays off twice.
For text, the goal is to match the semantic content and typical phrasing of the reference root causes (for the defect types the competition names: microcracks, hot spots, PID effects, encapsulation aging, glass damage). Leaving text blank is likely handled as a penalty or zero, but confirm that in the kit.
The baseline score is 0.6523.

One timing note: per the schedule on the page, prediction submissions closed on 2026/12/04, and the private leaderboard was announced on 2026/12/09. The report and source code submission window runs 2026/12/09 to 2026/12/16, so with today's date being December 23, those deadlines have passed. If you're asking to understand the scoring for your report or a post-mortem, the above applies; if you're hoping to still submit, check the organizer's announcements for any changes.

In AI CUP 2026 solar panel defect detection, which labels do I have to predict, in which image types do they appear, and what do I have to output for each defect?

The pages you shared don't give the exact label list, the image-type mapping, or the submission file format. Those are on the Data and Upload tabs of the AIdea page, which weren't in your documents. Here is what the documents do say, and what I can't confirm.

Labels

The introduction names these defect types: microcracks, hot spots, PID effects, encapsulation aging, and glass damage. It lists them as examples of the defects the competition concerns, not as the official label set, so the actual class names may differ.
The evaluation section says localization covers "Normal and all defect classes." So Normal is a class in its own right, but the documents don't explain how it is represented in a submission.

Image types

The competition uses visible-light (RGB) and thermal infrared (Thermal IR) images.
The documents don't say which defects appear in which modality. As general PV domain knowledge, not from the competition: hot spots and PID effects tend to show up in thermal images, and glass damage in RGB. Microcracks and encapsulation aging could appear in either. Check the training set rather than assuming this.

Output per defect
Two things, based on the evaluation description:

A polygon for the defect region. Localization is scored by TIoU against manually annotated ground-truth polygons, with penalties for missed, duplicate, and excessive detections.
A root cause text description for that region. It is scored with BERTScore-F1 against reference answers, and only for regions that were matched to a ground-truth instance.

Presumably each polygon also carries a class label, since localization is evaluated per class, but the documents don't state this.

Not specified in your documents

The exact class names and count
The submission file format (JSON, CSV, coordinate convention, field names)
The language of the root cause text, which is to be announced with the evaluation kit
How the Normal class is handled in predictions

The Data tab should have the dataset description and annotation format, the Upload tab the submission format, and the evaluation kit has the scoring details. If something is still unclear, the organizers' contact is aicup2026.solardefect@gmail.com. If you paste the Data or Upload page text here, I can walk through it with you.

In the AI CUP 2026 solar panel dataset there is a file train_groups.csv. How should I split my validation set, and why?

I can't tell you what's in train_groups.csv. It isn't mentioned in any of the pages you shared, so I'm inferring from the name. If it assigns each training image to a group (same panel, site, scene, or capture session), the standard advice is to split by group, not by image.

How to split

Use a group-aware split. GroupKFold, or StratifiedGroupKFold if you also want to balance classes, with the group column from that file. No group should appear in both train and validation.
Stratify by defect class where you can. In a few-shot setting some classes have very few examples. Check that each fold has at least a few instances of every class, including Normal. If a class is too rare for k-fold, use fewer folds or a leave-groups-out scheme.
Keep paired images together. If the same panel has both an RGB and a thermal image, both belong in the same split.
Split before augmenting or generating data. Augmented copies and synthetic images should only go into the training portion, derived from training images. Otherwise near-copies of validation images leak into training.
Inspect the file first. Check the columns and group sizes, and whether the groups are balanced across classes. A single huge group can make folds very uneven.

Why

Leakage. Images from the same panel or scene are near-duplicates in appearance. A random split lets the model memorize that panel, so validation scores look inflated and don't predict performance on unseen test panels.
Generalization is the goal. The competition emphasizes few-shot learning, weather adaptation, and generalization. A group split measures what the test set will measure: performance on panels and conditions the model hasn't seen.
Text scoring depends on matching. F1_TEXT only counts regions matched to ground truth, and descriptions for the same panel or defect type are likely similar. A leaky split would inflate both localization and text scores.
Reliable model selection. An honest validation score is what lets you compare augmentation, synthetic data, and VLM prompting choices.

Evaluating on the split
Score validation with the same formula as the competition, 0.7 × F1_TIoU + 0.3 × F1_TEXT. The official evaluation kit is best if you have it. If not, approximate it with polygon IoU matching plus BERTScore-F1 on matched regions, and treat the absolute numbers as approximate.

If you paste a few rows and the header of train_groups.csv, I can tell you what the grouping likely represents and suggest a concrete fold setup.

In the AI CUP 2026 solar panel dataset, hotspot boxes are much rarer than solar_panel boxes. I think I need to handle class imbalance but I don't know where to start. Can you help?

Here is a practical order to work in. I haven't seen the dataset, so I'm going on what you describe.

1. Measure the imbalance first

Count instances per class, and also images containing each class. A class can be rare in boxes but present in many images, or the reverse.
Break this down by modality (RGB vs thermal) and by fold of your group split.
Look at box sizes. If solar_panel boxes are large and hotspot boxes are tiny, you have a size imbalance as well as a count imbalance, and the size problem is often the harder one.

2. Check how solar_panel is used

The competition pages describe polygon ground truth, not boxes, so confirm the actual annotation format in your data.
If solar_panel is a context class (the panel region) rather than a defect, consider a two-stage pipeline: detect the panel, crop it, then run the defect detector on the crop. Hotspots then take up a much larger fraction of the input.

3. Cheap fixes, roughly in order of effort

Repeat-factor or class-aware sampling. Oversample images containing hotspots so they appear more often per epoch. Do this on the training split only.
Class-weighted or focal loss. It's easy to add, but it often helps less than sampling changes in detection, so treat it as a complement.
Higher input resolution or tiling. This helps small objects like hotspots survive downsampling.
Copy-paste augmentation. Paste real hotspot instances onto other panel images, with realistic blending. This fits the competition's data-generation theme, but it must be built from training images only.
Per-class confidence thresholds. Tune them on validation. Rare classes often need a lower threshold than the dominant one.
Hard-negative handling. Check whether your false positives are hotspot-like regions such as reflections or panel edges, and add those as negatives.

4. Synthetic data and pretrained models
   You can use generated images and pretrained models, but the rules require the names, sources, licenses, and actual uses to be described in the final report. Keep notes as you go, and keep generated images out of validation.

5. Evaluate per class

The scoring covers Normal and all defect classes, and the page says the per-class aggregation is set by the official evaluation program. If rare classes count equally, a model that only nails solar_panel will score poorly.
Report per-class precision, recall, and F1 on a validation set that keeps the natural class distribution. Don't resample validation.
Compare changes using the per-class numbers, not just the overall score.

6. Remember the text component
   Root-cause text is only scored for matched regions. Missed hotspots lose both localization and text credit, which is another reason to prioritize recall on rare classes.

A good first experiment is repeat-factor sampling plus higher resolution, compared against your baseline on per-class F1. If you share your class counts and typical box sizes per class, I can suggest which of these is likely to matter most.

One timing note: submissions closed on 2026/12/04, so if you're doing this for the report or a post-mortem, the same advice applies, but you can't improve the leaderboard score anymore.

For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs while solar_panel is high. I already tried training for more epochs. What should I do?

Near-zero mAP on one class while another is high usually means a data or setup problem, not too few epochs. Here is the order I'd check, since the cheap checks come first.

1. Check whether it's a bug (do this first)

Class IDs. Confirm the crack class ID in your label files matches data.yaml, and that the converted labels contain it at all. A mapping error after converting polygons to YOLO format is a common cause.
Label counts. Count crack instances in the train and val label files. If val has only a handful, mAP is nearly meaningless.
Draw the labels. Plot 20 or so crack-labeled training images with their boxes. Check that the boxes sit on the cracks.
Train-set mAP for crack. If it's also near 0 on the training data, the model isn't learning the class (a data, resolution, or label problem). If it's high on train but ~0 on val, it's overfitting or a train/val distribution gap.

2. Look at the geometry of cracks

Cracks are thin, elongated, often diagonal, and small relative to the panel.
If your annotations are polygons converted to axis-aligned boxes, a diagonal crack becomes a large, mostly empty box. IoU against such boxes is hard to hit, and the box doesn't match what the model sees. Training a segmentation model (e.g. YOLO-seg) on the polygons usually fits this better.
Check the box sizes. If they're only a few pixels after resizing to imgsz, the cracks are vanishing in downsampling.

3. Fixes for the small, thin object problem

Raise imgsz (e.g. 960 or 1280 if memory allows), or tile the images into overlapping crops for training and inference.
Two-stage approach. Since solar_panel is detected well, crop to the panel region and train the crack detector on crops. Cracks then occupy more of the input.
Augmentation. Mosaic and aggressive scale-down can shrink cracks to nothing. Try reducing mosaic or scale augmentation, or turning mosaic off for the last epochs. Avoid augmentations that blur out fine detail.
Oversample crack images (repeat-factor sampling) so the class isn't drowned out by solar_panel.

4. Check the evaluation side

Evaluate at a low confidence threshold (e.g. 0.001, the usual setting for mAP) and look at the actual predictions on crack images. If the model predicts cracks but with low confidence or poorly aligned boxes, it's a localization problem. If it predicts nothing, it's a detection or learning problem.
Look at mAP@0.5 versus mAP@0.5:0.95. If mAP@0.5 is much higher, your boxes are roughly right but imprecise, which is expected for thin objects.

5. Check the modality
   Cracks may be much harder or practically invisible in thermal images compared with RGB. Look at the per-modality results, and consider training separate models or feeding the modality as a condition.

What I'd try first: verify class IDs and visualize the labels (step 1), then compare train vs val crack mAP. Next, increase imgsz and reduce mosaic/scale augmentation. If polygons are being collapsed into boxes, move to segmentation.

If you tell me your imgsz, the YOLO version, how labels were converted, and the typical crack size in pixels, I can narrow it down further.

For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code to fine-tune a vision-language model that generates the reasons?

Here is a complete script. I haven't seen the real data, so the manifest format is an assumption you'll need to adapt in one place (load_manifest). It fine-tunes Qwen2-VL-2B-Instruct with LoRA on defect crops, conditioned on the class label, to generate the reason text.

Assumptions

You have a JSONL manifest with one line per ground-truth defect: image, polygon (list of [x, y]), label, reason, group (from train_groups.csv), and optionally modality ("RGB" or "Thermal").
The target language is whatever the reference reasons use. The language and BERTScore settings come with the official kit, so set BERT_LANG to match.
You need a GPU with bf16 support (L4 or A100 on Colab). A T4 will struggle.
python

# pip install -U transformers peft accelerate bert_score pillow scikit-learn

import json, random
import numpy as np, torch
from PIL import Image
from sklearn.model_selection import GroupShuffleSplit
from transformers import (Qwen2VLForConditionalGeneration, AutoProcessor,
Trainer, TrainingArguments)
from peft import LoraConfig, get_peft_model

MODEL = "Qwen/Qwen2-VL-2B-Instruct"
MANIFEST = "train_regions.jsonl" # <-- your file
OUT_DIR = "qwen2vl_reason_lora"
BERT_LANG = "zh" # "en" if references are English
MARGIN = 0.25 # context around the defect box
SEED = 42
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)

# ---------- data ----------

def load_manifest(path):
rows = []
with open(path, encoding="utf-8") as f:
for line in f:
r = json.loads(line) # ADAPT HERE if your field names differ
rows.append(dict(image=r["image"], polygon=r["polygon"], label=r["label"],
reason=r["reason"], group=r.get("group", r["image"]),
modality=r.get("modality", "unknown")))
return rows

def crop_region(img, polygon, margin=MARGIN, min_side=64):
xs = [p[0] for p in polygon]; ys = [p[1] for p in polygon]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
w, h = max(x1 - x0, min_side), max(y1 - y0, min_side)
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
w, h = w _ (1 + 2 _ margin), h _ (1 + 2 _ margin)
box = (max(0, cx - w / 2), max(0, cy - h / 2),
min(img.width, cx + w / 2), min(img.height, cy + h / 2))
return img.crop(tuple(int(v) for v in box))

def build_messages(ex):
q = (f"This is a {ex['modality']} image crop of a solar panel region labeled "
f"'{ex['label']}'. Explain the root cause of this defect.")
return [{"role": "user",
"content": [{"type": "image"}, {"type": "text", "text": q}]}]

class RegionDataset(torch.utils.data.Dataset):
def **init**(self, rows): self.rows = rows
def **len**(self): return len(self.rows)
def **getitem**(self, i):
r = self.rows[i]
img = Image.open(r["image"]).convert("RGB")
return dict(r, crop=crop_region(img, r["polygon"]))

rows = load_manifest(MANIFEST)
groups = [r["group"] for r in rows]
tr_idx, va_idx = next(GroupShuffleSplit(1, test_size=0.15, random_state=SEED)
.split(rows, groups=groups)) # group-aware split
train_rows = [rows[i] for i in tr_idx]; val_rows = [rows[i] for i in va_idx]
print(len(train_rows), "train /", len(val_rows), "val")

# ---------- model ----------

processor = AutoProcessor.from_pretrained(MODEL, min_pixels=64 _ 28 _ 28,
max_pixels=256 _ 28 _ 28)
model = Qwen2VLForConditionalGeneration.from_pretrained(
MODEL, torch_dtype=torch.bfloat16, device_map="auto")
model.gradient_checkpointing_enable()
model.enable_input_require_grads()
model = get_peft_model(model, LoraConfig(
r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM", # these names exist only in the language model, so the vision tower stays frozen
target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
"gate_proj", "up_proj", "down_proj"]))
model.print_trainable_parameters()

# ---------- collator (loss only on the answer tokens) ----------

processor.tokenizer.padding_side = "right"

def collate(batch):
texts, images, prompt_lens = [], [], []
for ex in batch:
prompt = processor.apply_chat_template(
build_messages(ex), tokenize=False, add_generation_prompt=True)
p = processor(text=[prompt], images=[ex["crop"]], return_tensors="pt")
prompt_lens.append(p["input_ids"].shape[1])
texts.append(prompt + ex["reason"] + "<|im_end|>\n")
images.append(ex["crop"])
enc = processor(text=texts, images=images, return_tensors="pt", padding=True)
labels = enc["input_ids"].clone()
for i, pl in enumerate(prompt_lens):
labels[i, :pl] = -100
labels[enc["attention_mask"] == 0] = -100
enc["labels"] = labels
return enc

args = TrainingArguments(
output_dir=OUT_DIR, num_train_epochs=3,
per_device_train_batch_size=2, gradient_accumulation_steps=8,
learning_rate=2e-4, lr_scheduler_type="cosine", warmup_ratio=0.05,
bf16=True, logging_steps=10, save_strategy="epoch", save_total_limit=2,
remove_unused_columns=False, report_to="none", seed=SEED,
dataloader_num_workers=2)
trainer = Trainer(model=model, args=args, data_collator=collate,
train_dataset=RegionDataset(train_rows))
trainer.train()
model.save_pretrained(OUT_DIR) # saves the LoRA adapter
processor.save_pretrained(OUT_DIR)

# ---------- inference ----------

@torch.no_grad()
def generate_reason(crop, label, modality="unknown", max_new_tokens=96):
model.eval()
processor.tokenizer.padding_side = "left"
prompt = processor.apply_chat_template(
build_messages(dict(label=label, modality=modality)),
tokenize=False, add_generation_prompt=True)
inputs = processor(text=[prompt], images=[crop], return_tensors="pt").to(model.device)
out = model.generate(\*\*inputs, max_new_tokens=max_new_tokens,
do_sample=False, num_beams=3, repetition_penalty=1.05)
return processor.batch_decode(out[:, inputs["input_ids"].shape[1]:],
skip_special_tokens=True)[0].strip()

def predict_for_image(image_path, detections, modality="unknown"):
"""detections: [{'polygon': [[x,y],...], 'label': str}, ...] from your detector."""
img = Image.open(image_path).convert("RGB")
return [dict(d, reason=generate_reason(crop_region(img, d["polygon"]),
d["label"], modality))
for d in detections]

# ---------- validation with BERTScore (approximates F1_TEXT) ----------

def evaluate*text(val_rows, n=200):
from bert_score import score
ds = RegionDataset(val_rows[:n])
preds, refs = [], []
for i in range(len(ds)):
ex = ds[i]
preds.append(generate_reason(ex["crop"], ex["label"], ex["modality"]))
refs.append(ex["reason"])
*, \_, f1 = score(preds, refs, lang=BERT_LANG, verbose=False)
print("BERTScore F1:", f1.mean().item())
return preds, refs

evaluate_text(val_rows)

Notes

Sanity baseline. Before trusting the number, compute BERTScore for a trivial baseline that outputs the most common reference reason for each class. If the fine-tuned model barely beats it, the model is mostly learning class templates, which is fine for this metric, but you'd then know a retrieval approach is competitive.
Matching matters. F1_TEXT only counts regions matched to ground truth. Here, training uses ground-truth polygons, but at inference the crops come from your detector's predicted polygons, so train with some jitter on the box if your detections are imprecise.
BERTScore settings. The official kit specifies the model and normalization, so the number from bert_score here is only an approximation.
Rules. The pretrained VLM's name, source, license, and use (Qwen2-VL-2B-Instruct, Apache-2.0 at time of writing, so verify) must be listed in the report, along with any extra data.
Timing. Submissions closed 2026/12/04 and the report/code window ended 2026/12/16, so this is useful for a post-mortem or your own project, not the leaderboard.

If you paste a few real manifest rows or the reason examples, I can adjust the prompt, the loader, and the language settings to match.

My AI CUP 2026 solar panel submission JSON was rejected. What format rules should I check?

The pages you shared don't define the submission format, so I can't tell you the exact rules. The Upload tab on AIdea and the official evaluation kit define them, and the rejection message on the Upload page usually names the failing check. Start there. Here are the common causes of rejected JSON in competitions like this, in the order I'd check them.

1. Read the error message
   It often points to a specific field, line, or image ID. Fixing what it names is faster than guessing.

2. File-level checks

It must parse as valid JSON (no trailing commas, NaN/Infinity, single quotes, or comments). Try python -m json.tool your_file.json.
UTF-8 encoding, especially if the root-cause text is in Chinese. Write with json.dump(..., ensure_ascii=False) and encoding="utf-8".
The exact filename and extension the platform expects, and the zip structure if it requires one.
The top-level structure (a list vs. a dict keyed by image ID) must match the sample submission.

3. Coverage

Every test image must be present, and none may be extra or duplicated.
Image IDs or filenames must match the test set exactly, including extension and case. Don't use paths with folder prefixes unless the sample does.
Images with no detections usually still need an entry (an empty list), not a missing key. Confirm how Normal is meant to be represented.

4. Field-level checks

Key names must match the sample exactly (case and spelling).
Label strings must be from the official class list, spelled identically.
Polygons: the expected structure (flat [x1,y1,x2,y2,...] vs. [[x,y],...]), at least 3 points, numeric values rather than strings, and the coordinate convention (pixels vs. normalized, original image size vs. resized). Check for self-intersecting or degenerate polygons and points outside the image.
The root cause text must be a string, not null or a list. Blank text is handled by the official kit, so don't assume it's accepted.
Numeric types: convert NumPy float32/int64 to Python types, which otherwise cause serialization errors or malformed output.
A confidence score field, if the sample includes one.

5. Validate against the sample
   Load the organizer's sample submission and your file, then compare their keys, nesting, and types programmatically. A short script that asserts equal key sets and types per field catches most problems.

6. Limits
   Check for file-size limits and whether a very long text field or a huge number of low-confidence detections is being truncated or rejected.

If you paste the exact rejection message and the first few entries of your JSON (plus one entry from the sample submission), I can point to the likely mismatch.

One timing note: per the schedule on the page, prediction submissions closed on 2026/12/04. If you're fixing this now, it won't change the leaderboard unless the organizers have announced an extension, so check the AIdea announcements or contact aicup2026.solardefect@gmail.com.

In AI CUP 2026 solar panel defect detection, what language should the reason field be written in, and why does it matter for the score?

The documents don't settle the language. The Introduction and Evaluation sections say the language used for root cause text and the BERTScore model settings "will be announced together with the evaluation kit." So the authoritative answer is in the official kit or the organizers' announcements, and I can't tell you which language it specifies. If you've already read the kit, trust that over anything here. Otherwise, check the Data and Upload tabs and the AIdea announcements, or ask aicup2026.solardefect@gmail.com.

The most reliable shortcut is to look at the reason fields in the training data. The reference answers in the test set are almost certainly written in the same language as the training references, so match what you see there, including terminology and typical phrasing.

Why it matters for the score

F1_TEXT is the BERTScore F1 between your text and the reference answers, and it contributes 30% of the final score (F1 = 0.7 × F1_TIoU + 0.3 × F1_TEXT).

BERTScore compares contextual embeddings from a specific model. If that model is English-only, Chinese text would be tokenized into mostly unknown or fragmented pieces and score very low. If it's multilingual or Chinese-specific, the language still has to match the references, because embeddings of a sentence in one language and its translation are similar but not identical, so a language mismatch costs similarity even with a multilingual model.
Matching language and phrasing gives the best similarity. BERTScore rewards semantic closeness, but in practice it also favors the same vocabulary and style as the references. Translating your output into a different language than the references usually lowers the score.
Mixed language hurts too. Switching between languages within a reason, or using English defect names inside Chinese sentences when the references don't, can reduce token-level matches.
Text only counts for matched regions. The language choice only affects the score for defects your detector localized correctly, which is another reason localization comes first.

Practical steps

Read 30 or so training reason strings and note the language, length, and recurring phrases per defect class.
Set your VLM's prompt and fine-tuning targets in that language. In the earlier script, make BERT_LANG match it.
When the official kit specifies the BERTScore model, run your validation with that exact model, not the default.
Keep output length similar to the references, since very long or very short text shifts precision and recall.

As a reminder, submissions closed on 2026/12/04, so this is for your report or post-mortem rather than the leaderboard.

This is my AI CUP 2026 training code. The loss oscillates a lot, crack mAP is near 0 and my validation score is much higher than the leaderboard. Can you find the bug and tell me how to fix it?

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

I can see several bugs in this snippet. Two of them directly explain your symptoms, and a few more would hurt even after those are fixed. I can't see my_dataset.py, so the dataset-side issues are things to check, not confirmed bugs.

Confirmed bugs in the code

opt.zero_grad() is missing. Gradients accumulate across every step, so each update is the sum of all previous gradients. This alone causes wild loss oscillation and unstable training.
lr=1e-2 with Adam is far too high for fine-tuning a detector. Typical values are 1e-4 to 1e-3 (or 1e-5 to 1e-4 for a pretrained backbone). It compounds the oscillation, and rare classes like crack are the first to be wrecked.
Validation runs in model.train() mode. BatchNorm uses and updates batch statistics, and dropout stays active, so your validation numbers are noisy and the model is slightly altered by validation. Use model.eval().
You only track validation loss, never mAP or per-class metrics. Loss can look fine while crack AP is zero, and you won't see per-class failure until the leaderboard shows it.
You save the last epoch, not the best one by validation metric.

Why your validation score is much higher than the leaderboard

random_split splits by image, not by group. Images from the same panel, scene, or session end up in both train and validation, so the model is effectively tested on near-duplicates it has seen. That inflates validation. Use a group-aware split with train_groups.csv (GroupKFold or GroupShuffleSplit), as discussed earlier. This is the most likely cause of the gap, along with the validation-mode bug above.
Only EO (RGB) data is loaded from train/EO/.... If the test set includes thermal images, your validation never measures that distribution. Check whether the test set contains modalities your validation doesn't cover.
Validation loss is not the competition metric. The leaderboard uses 0.7 × F1_TIoU + 0.3 × F1_TEXT, and the text part is absent from this loop. Validate with polygon matching and F1 at the competition's settings so the numbers are comparable.

Why crack mAP is near 0

Beyond the LR and gradient bugs, which can prevent any rare class from learning, check these (I can't verify them without your dataset code):

Class mapping. CLASSES uses "Hot Spot" and "crack" as keys. If the label files spell these differently (case, spaces, e.g. "Crack", "hotspot"), the lookup may silently drop or mislabel those instances. Print the unique label strings found in the files and assert they all map.
Polygon-to-box conversion collapses thin diagonal cracks into mostly empty boxes. Consider a segmentation model.
Resolution and augmentation can erase thin cracks. See the earlier suggestions: higher imgsz or tiling, less aggressive scaling, and repeat-factor oversampling of crack images.
Targets format. Confirm targets contain crack instances at all (count them per class in the loader).

Corrected loop

python
import copy, torch
from torch.utils.data import DataLoader, Subset
from sklearn.model_selection import GroupShuffleSplit
import pandas as pd
from my_dataset import SolarDataset, build_detector

ds = SolarDataset("train/EO/image", "train/EO/label")

# group-aware split (adapt the column names to train_groups.csv)

groups_df = pd.read_csv("train_groups.csv")
groups = [group_of(ds, i, groups_df) for i in range(len(ds))] # map each sample to its group
tr_idx, va_idx = next(GroupShuffleSplit(1, test_size=0.2, random_state=42)
.split(range(len(ds)), groups=groups))
train_ds, val_ds = Subset(ds, tr_idx), Subset(ds, va_idx)

train_dl = DataLoader(train_ds, batch_size=8, shuffle=True, collate_fn=ds.collate_fn)
val_dl = DataLoader(val_ds, batch_size=8, collate_fn=ds.collate_fn)

CLASSES = {"solar_panel": 0, "Hot Spot": 1, "crack": 2}
model = build_detector(num_classes=len(CLASSES)).cuda()
opt = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-4)
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=50)

best, best*state = -1, None
for epoch in range(50):
model.train()
for imgs, targets in train_dl:
imgs = imgs.cuda()
loss = model(imgs, targets)
opt.zero_grad(set_to_none=True)
loss.backward()
torch.nn.utils.clip_grad_norm*(model.parameters(), 10.0)
opt.step()
sched.step()

    model.eval()
    with torch.no_grad():
        metrics = evaluate(model, val_dl)  # per-class precision/recall/F1 or AP at IoU thresholds
    print(epoch, {k: round(v, 3) for k, v in metrics.items()})
    score = metrics["mean_f1"]
    if score > best:
        best, best_state = score, copy.deepcopy(model.state_dict())

torch.save(best_state, "best.pt")

Notes on it: group_of and evaluate are placeholders you need to write for your dataset, and ds.collate_fn assumes your dataset defines one (detection targets usually need a custom collate). In eval mode, many detector APIs return predictions instead of a loss, so evaluate should call the model the way your build_detector expects. Also, model(imgs, targets) returning a single scalar in eval mode is unusual, so check your own code there.

Order I'd fix things in

Add zero_grad, lower the LR, and switch validation to eval(). Re-run and see if the oscillation stops.
Switch to a group-based split and re-check validation. Expect the score to drop, and the drop will be closer to the leaderboard.
Print per-class instance counts and unique label strings to rule out a mapping bug.
Then work on crack-specific issues (resolution, segmentation, oversampling).

For timing: submissions closed 2026/12/04, so these fixes are for your report or post-mortem, not the leaderboard. If you share SolarDataset and a few label files, I can check the class mapping and target format directly.

For AI CUP 2026 solar panel defect detection, when is the report and source code due, and which images are in the Private leaderboard subset?

Report and source code deadline

Per the schedule on the AIdea Introduction page, the report and source code submission period runs from 2026/12/09 00:00:00 to 2026/12/16 23:59:59 (Taiwan time, UTC+8). Only designated teams must submit, and the page says the organizer's official announcements prevail over the listed schedule. Since today is December 23, that window has already closed according to the page. If you were designated and missed it, or you think an extension was announced, contact the organizers at aicup2026.solardefect@gmail.com right away, because the rules say incomplete or non-reproducible submissions can affect ranking and award eligibility.

The materials required include data preprocessing, training, and inference code, model weights, parameter settings, the execution environment, and descriptions of any extra data, models, or resources. The code must run in the organizer's specified environment or in Google Colab.

Which images are in the Private subset

Your documents don't say, and there's probably no subset in the sense you may be imagining. The rules state that Public and Private evaluations use the same Testing set submission records and the same submission count. Your last valid submission before the deadline is automatically used for the Private score, and you submit nothing separately. The pages don't say whether the Public score is computed on a portion of the test images with the Private score covering a different portion or all of them, and no image list is published. Organizers normally keep that split hidden, so you can't determine it from the data, and trying to infer it from leaderboard probing would risk running afoul of the rules about leaderboard misuse.

For the Private score, the Private Leaderboard was scheduled for announcement on 2026/12/09, and final rankings are expected on 2027/01/13. For any detail about how the evaluation split is defined, the organizers are the only reliable source.
