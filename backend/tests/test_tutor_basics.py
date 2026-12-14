import json

import pytest

from app.config import settings
from app.tutor import logger
from app.tutor.stage import suggest_stage
from app.tutor.tiers import next_state


def test_more_hints_climbs_to_three_and_stops():
    tier, q = 1, 1
    for expected in (2, 3, 3):
        tier, q = next_state(tier, q, "more_hints")
        assert tier == expected and q == 1


def test_new_question_resets_tier():
    assert next_state(3, 4, "new_question") == (1, 5)


def test_follow_up_keeps_tier():
    assert next_state(2, 1, "ask") == (2, 1)


@pytest.mark.parametrize(
    "question,stage",
    [
        ("How is F1_TIoU computed?", "task"),
        ("Dữ liệu có bị mất cân bằng lớp không? Nhãn hotspot chỉ có trong ảnh IR?", "data"),
        ("我的模型訓練時 loss 不下降", "modeling"),
        ("My submission json got rejected, what format does reason need?", "submission"),
        ("Viết báo cáo phân tích lỗi sau private leaderboard", "review"),
    ],
)
def test_stage_suggestion(question, stage):
    assert suggest_stage(question) == stage


def test_stage_falls_back_to_previous():
    assert suggest_stage("hello", previous="modeling") == "modeling"


@pytest.fixture
def tmp_log(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "log_dir", tmp_path)
    return tmp_path / "turns.jsonl"


def _write_turns(n=3):
    for i in range(n):
        logger.append_turn({"thread_id": 1, "role": "user", "stage": "data", "tier": 1, "lang": "vi", "content": f"q{i}"})


def test_log_chain_verifies(tmp_log):
    _write_turns()
    assert logger.verify(tmp_log) == (True, 3, "ok")


def test_log_detects_edit(tmp_log):
    _write_turns()
    lines = tmp_log.read_text(encoding="utf-8").splitlines()
    rec = json.loads(lines[1])
    rec["content"] = "edited"
    lines[1] = json.dumps(rec, ensure_ascii=False)
    tmp_log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok, _, msg = logger.verify(tmp_log)
    assert not ok and "line 2" in msg


def test_log_detects_deleted_line(tmp_log):
    _write_turns()
    lines = tmp_log.read_text(encoding="utf-8").splitlines()
    tmp_log.write_text("\n".join([lines[0], lines[2]]) + "\n", encoding="utf-8")
    ok, _, msg = logger.verify(tmp_log)
    assert not ok and "line 2" in msg


def test_report_deadline_question_is_review_stage():
    assert suggest_stage("Thời gian nộp báo cáo và source code là khi nào?") == "review"
