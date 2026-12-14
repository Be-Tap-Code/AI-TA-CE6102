import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { STAGES } from "../i18n";
import { Button, Icon } from "./ui";

// Stage dropdown follows an automatic suggestion while the student types,
// until they pick a stage by hand (then their choice sticks for this question).
export default function Composer({ t, busy, tier, hasQuestion, stage, setStage, onSend, webAvailable }) {
  const [text, setText] = useState("");
  const [web, setWeb] = useState(false); // external web search for the next turn only
  const [manualStage, setManualStage] = useState(false);
  const [armed, setArmed] = useState(false); // "New question" pressed with an empty box
  const [suggested, setSuggested] = useState(false);
  const area = useRef(null);

  useEffect(() => {
    if (manualStage || text.trim().length < 6) return;
    const id = setTimeout(async () => {
      try {
        const { stage: s } = await api.suggestStage(text, stage);
        setStage(s);
        setSuggested(true);
      } catch {
        /* keep the current stage */
      }
    }, 450);
    return () => clearTimeout(id);
  }, [text, manualStage]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const el = area.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [text]);

  const submit = (action) => {
    const message = text.trim();
    if (busy || (action !== "more_hints" && !message)) return;
    onSend(action, message, web && webAvailable);
    setText("");
    setArmed(false);
    setWeb(false);
    if (action === "new_question") setManualStage(false);
  };

  const send = () => submit(armed || !hasQuestion ? "new_question" : "ask");
  const newQuestion = () => (text.trim() ? submit("new_question") : setArmed((v) => !v));

  return (
    <div className="border-t border-separator bg-bg/90 px-3 pb-3 pt-2 backdrop-blur sm:px-6">
      <div className="mx-auto max-w-3xl">
        {armed && (
          <div className="mb-2 flex items-center justify-between rounded-lg bg-accent-tint px-3 py-1.5 text-footnote text-accent-text">
            <span>{t.newQuestionArmed}</span>
            <button type="button" className="font-medium" onClick={() => setArmed(false)}>
              {t.cancel}
            </button>
          </div>
        )}
        <div className="rounded-2xl border border-separator bg-surface shadow-sm focus-within:border-accent/50">
          <textarea
            ref={area}
            rows={2}
            value={text}
            disabled={busy}
            placeholder={t.placeholder}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                send();
              }
            }}
            className="block w-full resize-none rounded-t-2xl bg-transparent px-4 pt-3 text-body text-label outline-none placeholder:text-label-3"
          />
          <div className="flex flex-wrap items-center gap-2 px-3 pb-2.5 pt-1">
            <label className="flex items-center gap-1.5 text-footnote text-label-2">
              <span>{t.stage}</span>
              <select
                value={stage}
                onChange={(e) => {
                  setStage(e.target.value);
                  setManualStage(true);
                  setSuggested(false);
                }}
                className="rounded-md bg-fill px-2 py-1 text-footnote text-label outline-none"
              >
                {STAGES.map((s) => (
                  <option key={s} value={s}>
                    {t.stages[s]}
                  </option>
                ))}
              </select>
              {suggested && !manualStage && <span className="text-caption text-label-3">({t.stageAuto})</span>}
            </label>
            <div className="ml-auto flex items-center gap-2">
              <button
                type="button"
                role="switch"
                aria-checked={web}
                disabled={busy || !webAvailable}
                title={webAvailable ? t.webToggleHint : t.webUnavailable}
                onClick={() => setWeb((v) => !v)}
                className={`inline-flex h-7 items-center gap-1 rounded-lg px-2.5 text-subhead font-medium transition disabled:opacity-40 ${
                  web ? "bg-sys-orange/15 text-sys-orange-text ring-1 ring-sys-orange/40" : "bg-fill text-label-2 hover:bg-fill-2"
                }`}
              >
                <Icon name="globe" size={14} />
                {t.webToggle}
              </button>
              <Button
                variant="gray"
                size="sm"
                icon="refresh"
                onClick={newQuestion}
                disabled={busy || !hasQuestion}
                className={armed ? "ring-2 ring-accent/40" : ""}
              >
                {t.newQuestion}
              </Button>
              <Button
                variant="tinted"
                size="sm"
                icon="lightbulb"
                onClick={() => submit("more_hints")}
                disabled={busy || !hasQuestion || tier >= 3}
              >
                {t.moreHints} ({Math.min(tier + 1, 3)}/3)
              </Button>
              <Button size="sm" onClick={send} disabled={busy || !text.trim()} loading={busy}>
                <Icon name="arrow-up" size={14} />
                {t.send}
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
