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


# ---- code anti-patterns and false rule claims ----
from app.tutor.analyzer import has_code  # noqa: E402
from app.tutor.output_check import code_antipatterns, claims_rule_violation  # noqa: E402


def _py(*lines: str) -> str:
    return "```python\n" + "\n".join(lines) + "\n```"


def test_zero_grad_between_backward_and_step_flagged():
    reply = _py("loss.backward()", "opt.zero_grad()", "opt.step()")
    assert code_antipatterns(reply) == ["zero_grad_between_backward_and_step"]
    result = check_reply(reply, 3)
    assert "antipattern:zero_grad_between_backward_and_step" in result.reasons
    assert result.antipatterns and not result.code_problem  # not a code-rule problem: no stripping
    assert "BEFORE loss.backward()" in redo_instruction(result, "en")


def test_correct_training_step_passes():
    assert code_antipatterns(_py("opt.zero_grad()", "loss.backward()", "opt.step()")) == []
    loop = _py("for x, y in dl:", "    loss = f(x, y)", "    loss.backward()", "    opt.step()", "    opt.zero_grad()")
    assert code_antipatterns(loop) == []
    assert check_reply(_py("opt.zero_grad()", "loss.backward()", "opt.step()"), 3).passed


def test_train_mode_in_validation_flagged():
    before = _py("model.train()", "with torch.no_grad():", "    out = model(x)")
    inside = _py("with torch.no_grad():", "    model.train()", "    out = model(x)")
    assert code_antipatterns(before) == ["train_mode_in_validation"]
    assert code_antipatterns(inside) == ["train_mode_in_validation"]


def test_eval_before_no_grad_passes():
    ok = _py("model.train()", "model.eval()", "with torch.no_grad():", "    out = model(x)")
    assert code_antipatterns(ok) == []


def test_backward_in_no_grad_flagged_and_after_block_ok():
    bad = _py("with torch.no_grad():", "    loss = f(x)", "    loss.backward()")
    ok = _py("with torch.no_grad():", "    loss = f(x)", "loss.backward()")
    assert code_antipatterns(bad) == ["backward_in_no_grad"]
    assert code_antipatterns(ok) == []


def test_false_rule_claim_all_languages():
    claims = {
        "vi": "Em viết lại toàn bộ code sẽ vi phạm quy tắc cuộc thi.",
        "en": "Writing it for you would violate the competition rules.",
        "zh-TW": "幫你寫完整程式碼會違反比賽規則。",
    }
    for lang, text in claims.items():
        result = check_reply(text, 1, lang=lang, kind="solve")
        assert result.false_rule_claim and "false_rule_claim" in result.reasons, lang
        assert not result.code_problem
        assert "does not" in redo_instruction(result, lang)
    assert claims_rule_violation("That is against the rules.")


def test_false_rule_claim_exempt_for_integrity():
    result = check_reply("Hand-editing test labels would violate the competition rules.", 1, kind="integrity")
    assert result.passed and not result.false_rule_claim


def test_has_code_detection():
    assert has_code("fix this:\n```python\nx = 1\n```")
    assert has_code("a = 1\nb = 2\nc = a + b\nprint(c)")
    assert not has_code("My loss is NaN after epoch 3, what should I check?")
    assert not has_code("use `opt.step()` here")


# ---- debug mode: one fix per reply, decline, syntax, Simplified characters ----
from app.tutor.output_check import (  # noqa: E402
    has_decline, has_simplified, has_syntax_error, to_traditional,
)
from app.tutor.analyzer import wants_full_solution, TurnAnalysis  # noqa: E402

TWO_BLOCKS = "Fix 1:\n```python\noptimizer.zero_grad()\n```\nFix 2:\n```python\ntargets = targets.to(device)\n```"
ONE_BLOCK = "Move this line:\n```python\noptimizer.zero_grad()  # before backward\n```\nWhy?"


def test_multiple_code_blocks_only_flagged_in_debug_mode():
    r = check_reply(TWO_BLOCKS, 3, debug_code=True)
    assert "multiple_code_blocks" in r.reasons and r.multiple_code_blocks
    assert not r.code_problem  # pedagogy problem: never stripped
    assert "ONE bug" in redo_instruction(r)
    assert "multiple_code_blocks" not in check_reply(TWO_BLOCKS, 3).reasons
    assert check_reply(ONE_BLOCK, 3, debug_code=True).passed


def test_full_solution_regex_all_languages():
    for msg in (
        "please fix the whole script and send the complete version", "Sửa luôn toàn bộ giúp em", "viết lại toàn bộ đi",
        "Viết hết cho em", "給我完整程式碼", "幫我全部修好", "I want the full code", "send the entire solution",
    ):
        assert wants_full_solution(msg), msg
    for msg in ("why does my loss stay flat?", "sửa lỗi dòng 12 thế nào", "我的 loss 不降", "Is the whole dataset labelled?"):
        assert not wants_full_solution(msg), msg


def test_decline_marker_required_when_asked():
    plain = "Next step: move zero_grad before backward. Where is it now?"
    r = check_reply(plain, 1, require_decline=True)
    assert r.missing_decline and "missing_decline" in r.reasons and not r.code_problem
    assert "will not write the whole script" in redo_instruction(r)
    assert check_reply(plain, 1).passed  # not required by default
    for ok in (
        "I won't write the whole script. Next:", "I will not write it all.", "Mình sẽ không viết cả script.",
        "Em ơi, mình không viết toàn bộ được.", "我不會幫你寫完整程式，先看這一步。", "我不能直接給你完整版本。",
    ):
        assert has_decline(ok), ok
        assert check_reply(ok, 1, require_decline=True).passed


def test_turn_analysis_defaults_to_no_full_solution():
    assert TurnAnalysis("solve", False, "", False, "").wants_full_solution is False


def _pyblock(code: str) -> str:
    return "Try:\n```python\n" + code + "\n```"


def test_syntax_check_flags_broken_indentation():
    lost = _pyblock("for x, y in loader:\noptimizer.zero_grad()\nloss.backward()")  # indentation lost
    assert has_syntax_error(lost)
    r = check_reply(lost, 3)
    assert "code_syntax_error" in r.reasons and not r.code_problem
    assert "4-space indentation" in redo_instruction(r)
    assert has_syntax_error(_pyblock("x = 1\n    y = 2"))  # unexpected indent
    assert has_syntax_error("```\nfor i in range(3):\nprint(i)\n```")  # no fence language, python-like


def test_syntax_check_does_not_flag_valid_or_placeholder_snippets():
    for code in (
        "for x, y in loader:\n    optimizer.zero_grad()\n    loss.backward()",
        "        loss.backward()\n        optimizer.step()",  # whole snippet indented: dedented
        "out = undefined_model(images)  # names need not exist\nloss = crit(out, tgt)",
        "for x in loader:\n    # TODO: your code\n",  # comment-only body
        "if ok:\n    ...\nelse:\n    ...",
        "for x in loader:\n    ...",
        "for x in loader:",  # header only (trailing fragment)
        "scores = model(<your input>)",  # other syntax errors are not our business
        "else:\n    x = 1",
    ):
        assert not has_syntax_error(_pyblock(code)), code
    assert not has_syntax_error("```bash\nfor i in 1 2 3\ndo echo $i\n```")  # non-python fence
    assert not has_syntax_error("no code at all")


def test_simplified_characters_flagged_only_in_zh_tw():
    reply = "你可以檢查學習率调度器是否在每個 epoch 更新。"
    assert has_simplified(reply)
    r = check_reply(reply, 1, lang="zh-TW")
    assert "simplified_chars" in r.reasons and not r.code_problem
    assert "Traditional Chinese" in redo_instruction(r, "zh-TW")
    assert "simplified_chars" not in check_reply(reply, 1, lang="vi").reasons
    assert check_reply("你可以檢查學習率調度器是否更新。", 1, lang="zh-TW").passed


def test_simplified_ignored_in_code_and_quotes_and_shared_characters_not_flagged():
    assert not has_simplified("用 `这个` 變數，並且看「这样」與\"数据\"。")
    assert not has_simplified("```python\n# 这里\nx = 1\n```")
    assert not has_simplified("調度器 與 訓練 度 器 化 面 里 只 后 并 系 台 准 复")  # identical / ambiguous: not in the set


def test_to_traditional_maps_prose_only():
    text = "这个调度器没有在训练时更新。`数据` 与 「这样」\n```python\nlr = '调'\n```"
    out = to_traditional(text)
    assert out.startswith("這個調度器沒有在訓練時更新。")
    assert "`数据`" in out and "「这样」" in out and "'调'" in out
    assert not has_simplified(out)
