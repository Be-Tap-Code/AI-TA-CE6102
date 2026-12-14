from app.tutor.output_check import check_reply, find_code_blocks, has_definition, redo_instruction, strip_code
from app.tutor.prompts import build_messages


def fenced(n: int, lang: str = "python") -> str:
    body = "\n".join(f"x{i} = {i}" for i in range(n))
    return f"Try this:\n```{lang}\n{body}\n```\nWhat do you see?"


def test_tier3_allows_ten_lines():
    assert check_reply(fenced(10), tier=3).passed


def test_tier3_blocks_eleven_lines():
    result = check_reply(fenced(11), tier=3)
    assert not result.passed
    assert result.code_lines == 11
    assert "too_much_code:11>10" in result.reasons


def test_nine_lines_pass_eleven_fail_boundary():
    assert check_reply(fenced(9), tier=3).passed
    assert not check_reply(fenced(11), tier=3).passed


def test_blank_and_comment_lines_not_counted():
    reply = "```python\n# step 1\n\nx = 1\n\n# step 2\ny = 2\n```"
    assert check_reply(reply, tier=2).code_lines == 2


def test_complete_function_blocked_even_if_short():
    reply = "```python\ndef f1(p, r):\n    return 2 * p * r / (p + r)\n```"
    result = check_reply(reply, tier=3)
    assert not result.passed
    assert result.has_definition


def test_complete_class_blocked():
    reply = "```python\nclass Model(nn.Module):\n    pass\n```"
    assert not check_reply(reply, tier=3).passed


def test_def_header_without_body_is_not_a_definition():
    assert not has_definition("def train(model, loader):")


def test_inline_code_is_not_counted():
    reply = "Look at `train_groups.csv` and use `GroupKFold` with `groups=df['group']`."
    result = check_reply(reply, tier=1)
    assert result.passed
    assert result.code_lines == 0


def test_tier1_blocks_any_code_block():
    assert not check_reply(fenced(1), tier=1).passed


def test_tier2_allows_three_lines():
    assert check_reply(fenced(3), tier=2).passed
    assert not check_reply(fenced(4), tier=2).passed


def test_multiple_blocks_are_summed():
    reply = fenced(6) + "\n\nThen:\n" + fenced(6)
    result = check_reply(reply, tier=3)
    assert result.code_lines == 12
    assert not result.passed


def test_unfenced_code_is_detected():
    reply = "Here is the idea:\nimport json\nwith open('sub.json') as f:\n    data = json.load(f)\nprint(len(data))\nThat's all."
    blocks = find_code_blocks(reply)
    assert len(blocks) == 1 and not blocks[0].fenced
    assert blocks[0].code_lines == 4


def test_prose_is_not_code():
    reply = "First, count the samples per class.\nThen compare EO and IR.\nWhat do you notice?"
    assert find_code_blocks(reply) == []


def test_strip_code_removes_blocks():
    out = strip_code(fenced(12), "vi")
    assert "x11 = 11" not in out
    assert "Thêm gợi ý" in out
    assert out.startswith("Try this:")


def test_repeat_of_previous_reply_is_flagged():
    prev = "Em thử chia validation theo group trong train_groups.csv. Em định giữ bao nhiêu group?"
    result = check_reply(prev + " Nhé.", tier=2, previous=prev)
    assert not result.passed and result.repeats_previous and not result.code_problem


def test_different_reply_is_not_a_repeat():
    prev = "Em thử chia validation theo group trong train_groups.csv."
    assert check_reply("Hãy đếm số box hotspot trong từng ảnh IR trước.", tier=2, previous=prev).passed


def test_tier3_more_hints_requires_example():
    assert "tier3_missing_example" in check_reply("Just think about it?", tier=3, require_example=True).reasons
    assert check_reply(fenced(4), tier=3, require_example=True).passed


def test_stray_chinese_in_vietnamese_reply_is_flagged():
    result = check_reply("Em có muốn biết thêm về cách gán nhãn cho từng loại瑕疵 không?", tier=1, lang="vi")
    assert "mixed_language" in result.reasons and not result.code_problem


def test_quoted_or_coded_chinese_is_allowed():
    ok = 'Ví dụ câu reason: "熱斑導致局部過熱" hoặc `模組隱裂`, em thử viết một câu tương tự?'
    assert check_reply(ok, tier=1, lang="vi").passed
    assert check_reply("你可以先檢查資料分布嗎？", tier=1, lang="zh-TW").passed  # zh-TW replies are Chinese


MODALITY_REPLY = (
    "`hotspot` 出現在 IR（熱紅外）影像，`crack` 出現在 EO（可見光，RGB）影像 [S1]。\n\n"
    "你是否需要了解這些標籤在資料集中的分布情況？"
)


def test_fully_chinese_reply_is_flagged_and_redo_names_language():
    for lang, name in (("en", "English"), ("vi", "Vietnamese")):
        result = check_reply(MODALITY_REPLY, tier=1, lang=lang)
        assert "mixed_language" in result.reasons
        redo = redo_instruction(result, lang)
        assert "WHOLE reply" in redo and name in redo
    assert check_reply(MODALITY_REPLY, tier=1, lang="zh-TW").passed


def test_user_message_ends_with_language_reminder():
    for lang, reminder in (("en", "Reply in English."), ("vi", "Trả lời bằng tiếng Việt."), ("zh-TW", "請用繁體中文回答。")):
        msgs = build_messages(question="q", history=[], sources=[], tier=1, stage="s", lang=lang, more_hints=True)
        assert msgs[-1]["content"].endswith(reminder)
