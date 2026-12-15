import { useState } from "react";
import Markdown from "./Markdown";
import { Badge, Icon } from "./ui";

const TIER_TONE = { 1: "teal", 2: "indigo", 3: "purple" };

function Sources({ sources, t }) {
  const [open, setOpen] = useState(false);
  if (!sources?.length) return null;
  return (
    <div className="mt-2">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="inline-flex items-center gap-1 text-footnote text-label-3 hover:text-label-2"
      >
        <Icon name={open ? "chevron-down" : "chevron-right"} size={12} />
        {t.sources} ({sources.length})
      </button>
      {open && (
        <ol className="mt-1.5 space-y-1.5">
          {sources.map((s, i) => (
            <li key={s.chunk_id} className="rounded-lg bg-surface-2 px-3 py-2 text-footnote text-label-2">
              <div className="font-medium text-label">
                [S{i + 1}] {s.title}
                {s.section ? ` — ${s.section.split(" > ").slice(-1)[0]}` : s.page ? ` — p.${s.page}` : ""}
              </div>
              <div className="mt-0.5 line-clamp-3 whitespace-pre-line">{s.text}</div>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

export default function Message({ msg, t }) {
  if (msg.role === "user") {
    return (
      <div className="flex justify-end animate-fade-up">
        <div className="max-w-[85%] rounded-2xl rounded-br-md bg-accent px-4 py-2.5 text-body text-on-accent shadow-xs">
          <div className="whitespace-pre-wrap break-words">{msg.content}</div>
        </div>
      </div>
    );
  }
  const check = msg.check;
  return (
    <div className="flex gap-3 animate-fade-up">
      <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent-tint text-accent-text">
        <Icon name="lightbulb" size={16} />
      </div>
      <div className="min-w-0 flex-1">
        <div className="mb-1 flex flex-wrap items-center gap-1.5">
          <Badge tone={TIER_TONE[msg.tier] || "gray"}>
            {t.tier} {msg.tier}/3 · {t.tiers[msg.tier]}{check?.auto_escalated ? ` ${t.autoTier}` : ""}
          </Badge>
          <Badge tone="gray">{t.stages[msg.stage] || msg.stage}</Badge>
          {msg.web_sources?.length > 0 && (
            <Badge tone="orange" title={t.webBadgeHint}>
              <Icon name="globe" size={11} /> {t.webBadge}
            </Badge>
          )}
          {check &&
            (check.fallback_stripped ? (
              <Badge tone="warning">{t.stripped}</Badge>
            ) : check.regenerations > 0 ? (
              <Badge tone="orange">{t.rewritten(check.regenerations)}</Badge>
            ) : (
              <Badge tone="green">
                <Icon name="check" size={11} /> {t.checked}
              </Badge>
            ))}
          {check?.critic_rewritten && <Badge tone="purple">{t.criticRewritten}</Badge>}
        </div>
        <div className="rounded-2xl rounded-tl-md bg-surface px-4 py-3 text-body text-label shadow-xs">
          <Markdown>{msg.content}</Markdown>
        </div>
        <Sources sources={msg.sources} t={t} />
      </div>
    </div>
  );
}
