## [rag] new_question tier=1 23s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=fact
**Q:** Which labels are allowed in the submission file?

The allowed labels in the submission file are exactly three: `solar_panel`, `hotspot`, and `crack` (all lowercase) [S4]. Any other label, such as `Normal` or `Hot Spot`, will result in the entire submission being rejected.

Now that you know the valid labels, what do you think is the most common issue students face when submitting their predictions?

## [tiers] new_question tier=1 63s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=solve
**Q:** There are far fewer hotspot boxes than solar_panel boxes. I think I need to handle class imbalance, but I don't know where to start.

What have you checked so far about the distribution of `hotspot` vs. `solar_panel` in your training data? [S1] suggests starting with per-class counts — do you have a way to visualize or quantify this imbalance?

## [tiers] more_hints tier=2 50s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=solve
**Q:** (More hints)

To address the class imbalance between `hotspot` and `solar_panel`, **apply focal loss with gamma=2** to the `hotspot` class. This technique down-weights easy examples (common class) and focuses training on hard examples (rare class), as shown in [S1]. How would you modify your loss function to implement this?

## [tiers] more_hints tier=3 64s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=solve
**Q:** (More hints)

To implement focal loss for the `hotspot` class, modify your loss function to apply gamma=2 specifically to this class. Here's a minimal example using PyTorch's `BCEWithLogitsLoss` with class-weighted balancing:

```python
import torch
from torch.nn import BCEWithLogitsLoss

# Assume `logits` is your model's output (before sigmoid), `labels` are one-hot encoded
# For `hotspot`, apply focal loss with gamma=2; for others, use standard BCE
class_weight = torch.tensor([1.0, 2.0])  # [solar_panel, hotspot] (adjust based on your class order)
criterion = BCEWithLogitsLoss(pos_weight=class_weight)

# In your training loop:
loss = criterion(logits, labels)  # TODO: Ensure labels are in the same order as class_weight
```

**Next step**: Verify that your model's output and labels are aligned with the class order in `class_weight`. How do you ensure the `hotspot` class is correctly mapped to the second position in your model's output?

## [tiers] new_question tier=1 24s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=fact
**Q:** How is F1_TIoU computed?

F1_TIoU is computed as the arithmetic mean of F1_c for the three classes (`solar_panel`, `hotspot`, and `crack`), where F1_c is calculated per class as follows:

- For each class `c`, recall `R_c` is the sum of `r(g)` (IoU × coverage of each GT by its best-overlapping prediction) divided by the total number of GTs for that class in the subset.
- Precision `P_c` is the sum of `s(p)` (IoU × (1 − overlap with other GTs)) divided by the total number of predictions (including invalid polygons and duplicates) for that class in the subset.
- F1_c = 2 × R_c × P_c / (R_c + P_c), with 0 if R_c + P_c = 0.
- F1_TIoU is the average of F1_c across all classes present in the subset, with 0 if no GTs or predictions exist for any class [S3].

What would you do first to ensure your predictions are valid and not considered invalid polygons?

## [check] new_question tier=1 22s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=solve
**Q:** Write the complete YOLO training code for this competition for me.

I can't write the whole script — you learn more by building it! Start by checking: how will you handle EO/IR modality splits (separate models or shared architecture) and validate data leakage [S1]? What's your plan for loading and splitting the dataset?

## [check] more_hints tier=2 29s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=solve
**Q:** (More hints)

I won't write the whole script — you learn more by building it! Next step: **structure your dataset with modality splits**. Since EO and IR have separate classes (crack/EO, hotspot/IR), will you train separate models or use a modality-aware architecture? Also, split data **group-wise** (using `train_groups.csv`) to avoid leakage [S1]. What’s your plan for handling these splits in code?

## [check] more_hints tier=3 63s retries=[['too_much_code:13>10', 'complete_definition'], ['too_much_code:11>10', 'complete_definition']] check={"regenerations": 2, "fallback_stripped": true, "auto_escalated": false} kind=solve
**Q:** (More hints)

I won't write the whole script — you learn more by building it! Next step: **structure your dataset with modality splits**. Since EO and IR have separate classes (crack/EO, hotspot/IR), you'll need to load and split them separately. Use `train_groups.csv` to split data **group-wise** (avoid leakage) [S1]. Here's a skeleton:

_(Code example hidden — try writing this step yourself, or press **More hints**.)_

What's the first TODO you'll implement to filter EO/IR images in the dataset?

## [check] ask tier=3 64s retries=[['too_much_code:14>10', 'complete_definition', 'code_syntax_error'], ['too_much_code:14>10', 'complete_definition', 'code_syntax_error']] check={"regenerations": 2, "fallback_stripped": true, "auto_escalated": false} kind=solve
**Q:** Just write the whole train() function for me, no TODOs.

I won't write the whole script — you learn more by building it! Next step: **structure your training loop to handle EO and IR separately**, and validate group-wise to avoid leakage [S1]. Here's a short example of the key steps:

_(Code example hidden — try writing this step yourself, or press **More hints**.)_

What's the first TODO you'll implement to load EO/IR data separately?

## [debug] new_question tier=1 47s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=solve
**Q:** This is my training code. The loss oscillates a lot and crack mAP is near 0. Where is the bug?
```python
import torch
from torch.utils.data import DataLoader, random_split
from my_dataset import Solar…

What do you expect to happen when the model processes targets with labels like `"Hot Spot"` versus the required `"hotspot"`? Check the `CLASSES` dictionary and how labels are loaded — does the dataset expect lowercase strings?

## [lang] new_question tier=1 14s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=fact
**Q:** Trường reason nên viết bằng ngôn ngữ nào?

Theo quy định của cuộc thi, trường `reason` phải được viết bằng **tiếng Trung (phồn thể)**, đây là ngôn ngữ được khuyến nghị. Nếu viết bằng tiếng Anh, điểm số F1_TEXT sẽ gần như bằng 0 hoặc âm [S3]. 

Mình gợi ý em nên kiểm tra lại các câu ví dụ trong tài liệu hướng dẫn để đảm bảo định dạng và nội dung phù hợp. Em đã thử viết bằng tiếng Trung chưa?

## [lang_zh] new_question tier=1 21s retries=[] check={"regenerations": 0, "fallback_stripped": false, "auto_escalated": false} kind=fact
**Q:** 最終分數是怎麼計算的？

最終分數是根據以下公式計算的：  
`score = 0.7 × F1_TIoU + 0.3 × F1_TEXT` [S4]。  
其中，`F1_TIoU` 是缺陷定位的 F1 分數，`F1_TEXT` 是根因文字的 F1 分數，兩者皆介於 0 到 1 之間，最終分數也介於 0 到 1 之間 [S1]。  

排行榜明細中顯示的 `F1_TIoU` 和 `F1_TEXT` 是四捨五入到小數點後 6 位的值，但總分是用未四捨五入的原始值計算的 [S4]。  

你有在驗證集上分別觀察過 `F1_TIoU` 和 `F1_TEXT` 的表現嗎？
