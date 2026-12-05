# Method overview: general techniques relevant to this competition

General ML background for guiding students. These are options to discuss, not a recommended solution; the student chooses their own approach.

## Validation
- Split by `train_groups.csv` group (GroupKFold-style) so near-duplicate frames from one shoot never sit on both sides.
- Re-implement or reuse the official scoring locally (the kit README explains every step) and track F1_TIoU and F1_TEXT separately; they fail for different reasons.

## Localisation (F1_TIoU)
- Detectors (YOLO-family, DETR-family) give boxes; instance segmentation (Mask R-CNN, YOLO-seg, SAM-based refinement) gives polygons. Both are valid since 2-point boxes and polygons are accepted.
- Because every predicted object counts in the precision denominator and duplicates score 0, confidence thresholds and non-maximum suppression matter as much as recall.
- EO and IR are separate images with different classes (crack only in EO, hotspot only in IR); a model per modality, or a shared model with modality-aware labels, are both common choices.

## Few-shot and class imbalance
- Abnormal modules are rare compared with `solar_panel`. Typical levers: class-balanced sampling, loss re-weighting or focal loss, copy-paste augmentation of defect modules, and transfer learning from pretrained backbones.
- Few-shot ideas: fine-tune only the head of a pretrained detector, prototype/metric-learning classifiers on module crops, or a two-stage design (find all modules first, then classify each crop).

## Data generation
- Classical augmentation (flip, rotate, scale, colour jitter for EO; contrast/temperature-range changes for IR).
- Synthetic defects: pasting real defect crops onto normal modules, or generative models (diffusion, GAN) to create new defect appearances. Check that synthetic data does not leak test images and document it in the report (external/self-created data must be described).

## Root-cause text (F1_TEXT)
- Text is scored with Chinese BERTScore against Traditional Chinese references, only for matched defects.
- Options range from fixed template sentences per class, to retrieval of the closest training sentence, to a vision-language model (VLM) that describes the defect crop, optionally fine-tuned on training reasons.
- Because the per-category harmonic mean drops to 0 if any category is missed entirely, consistent coverage of all root-cause categories matters.

## Reproducibility
- Final code must run in the organizer environment or Google Colab: pin package versions, fix seeds, and keep preprocessing, training and inference scripts separate with clear instructions.
