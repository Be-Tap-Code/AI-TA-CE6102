# PyTorch training pitfalls for detection tasks (symptom, cause, correct practice)

General background for debugging student training code. Not a competition rule; the student fixes their own code.

## Optimizer step order
- Symptom: loss never decreases, weights barely change.
- Cause: `optimizer.zero_grad()` placed after `loss.backward()` and before `optimizer.step()` wipes the gradients, so the step updates nothing. Forgetting `zero_grad()` entirely makes gradients accumulate across batches.
- Correct: per batch, `optimizer.zero_grad()` -> `loss.backward()` -> `optimizer.step()`.

## Train and eval mode
- Symptom: validation metrics are noisy or differ from a later test run.
- Cause: validating while the model is in train mode keeps dropout active and updates BatchNorm statistics.
- Correct: `model.eval()` plus `with torch.no_grad():` for validation, then `model.train()` before the next training epoch. Note that torchvision detection models return losses in train mode and predictions in eval mode.

## Device placement
- Symptom: "Expected all tensors to be on the same device" error, or training silently on CPU.
- Cause: only the images were moved to the GPU; targets (boxes, labels, masks) stayed on the CPU.
- Correct: move the model, the inputs AND every tensor in the targets to the same device.

## Learning rate scale
- Symptom: loss oscillates, jumps to NaN, or stays flat from the first epoch.
- Cause: a learning rate that is too large. Adam typically uses about 1e-4 to 1e-3; 1e-2 often diverges or oscillates. SGD with momentum commonly starts around 1e-2 to 1e-3.
- Correct: fine-tuning a pretrained detector usually needs a smaller rate (about 1e-4 or lower for the backbone); use a warm-up and a scheduler, and compare a few values.

## Label names and mapping
- Symptom: the model never predicts a class, mAP of a class is 0, or the submission is rejected.
- Cause: label strings that do not match the official ones (for example `Hot Spot` or `Hotspot` instead of `hotspot`), or a class-index mapping that differs between training and inference.
- Correct: the only valid strings are lowercase `solar_panel`, `hotspot`, `crack`. Keep one label-to-index dictionary and reuse it everywhere.
- Modality: `hotspot` appears only in IR images and `crack` only in EO images, so an EO-only dataset never contains `hotspot`. Check which modality your loader actually reads.

## Random split versus grouped split
- Symptom: validation score is high but the leaderboard score is much lower.
- Cause: `random_split` puts near-duplicate frames from the same shoot on both sides, leaking information.
- Correct: split by the `group` column of `train_groups.csv` (for example `GroupKFold`) so a whole group is either in training or in validation.

## Checkpointing
- Symptom: the final model is worse than an earlier epoch.
- Cause: saving only the last epoch after the model started overfitting.
- Correct: evaluate each epoch on the grouped validation set and save the best checkpoint (by the metric you care about), as well as the last one for resuming.

## Class imbalance
- Symptom: `solar_panel` AP is high but a rare class (`hotspot` or `crack`) has mAP near 0.
- Cause: the rare class has few examples, so the loss is dominated by the common class.
- Correct: check the per-class counts first, then consider class-balanced sampling, loss re-weighting or focal loss, and augmentation of the rare class. Always report per-class metrics, not only the mean.
