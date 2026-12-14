"""Suggests the AI CUP stage of a question (the student can change it in the UI).

Five stages, as in the course brief: task, data, modeling, submission, review.
Keyword scoring over vi / en / zh-TW; ties go to the earlier stage of the
competition, and no match keeps the previous stage (default "task").
"""

import re
import unicodedata

STAGES = ["task", "data", "modeling", "submission", "review"]

_KEYWORDS: dict[str, list[str]] = {
    "task": [
        "task", "rule", "rules", "metric", "score", "scoring", "f1", "tiou", "bertscore", "deadline", "timeline",
        "prize", "register", "registration", "team", "baseline score", "leaderboard rule", "allowed",
        "nhiem vu", "luat", "quy dinh", "diem", "cach tinh", "han", "dang ky", "giai thuong", "duoc phep",
        "任務", "規則", "評分", "分數", "指標", "期限", "報名", "獎金", "允許", "隊伍",
    ],
    "data": [
        "data", "dataset", "label", "labels", "annotation", "labelme", "polygon", "class", "imbalance",
        "eo", "ir", "rgb", "thermal", "image", "images", "split", "train_groups", "augment", "augmentation",
        "synthetic", "generate data", "eda", "distribution",
        "du lieu", "nhan", "gan nhan", "anh", "lop", "mat can bang", "chia", "tang cuong", "sinh du lieu",
        "資料", "標註", "標籤", "影像", "類別", "不平衡", "切分", "擴增", "生成", "熱影像", "紅外",
    ],
    "modeling": [
        "model", "train", "training", "loss", "yolo", "detector", "segmentation", "few-shot", "few shot",
        "vlm", "qwen", "llava", "fine-tune", "finetune", "lora", "epoch", "learning rate", "overfit",
        "backbone", "prompt", "inference", "gpu", "out of memory", "oom", "validation",
        "mo hinh", "huan luyen", "tinh chinh", "suy luan", "kiem dinh",
        "模型", "訓練", "微調", "損失", "推論", "驗證", "過擬合", "少樣本",
    ],
    "submission": [
        "submission", "submit", "upload", "json", "sample_submission", "make_submission", "format", "reason",
        "points", "rejected", "test_images", "csv",
        "nop", "nop bai", "dinh dang", "tai len", "bi tu choi",
        "提交", "上傳", "格式", "退件", "繳交",
    ],
    "review": [
        "review", "report", "reflection", "error analysis", "ablation", "why did", "improve", "private leaderboard",
        "final", "lesson", "compare", "source code", "report submission", "deliverable",
        "bao cao", "nop bao cao", "ma nguon", "danh gia", "phan tich loi", "rut kinh nghiem", "cai thien", "so sanh",
        "報告", "繳交報告", "原始碼", "檢討", "分析", "改進", "反思", "比較",
    ],
}


def _norm(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def suggest_stage(question: str, previous: str | None = None) -> str:
    text = _norm(question)
    scores = {}
    for stage, words in _KEYWORDS.items():
        score = 0
        for w in words:
            w_norm = _norm(w)
            if re.search(r"[㐀-鿿]", w_norm):
                score += text.count(w_norm)
            else:
                score += len(re.findall(rf"(?<![a-z0-9_]){re.escape(w_norm)}(?![a-z0-9_])", text))
        scores[stage] = score
    best = max(STAGES, key=lambda s: (scores[s], -STAGES.index(s)))
    if scores[best] == 0:
        return previous if previous in STAGES else "task"
    return best
