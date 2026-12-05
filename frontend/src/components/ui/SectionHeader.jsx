// Section title inside a page. variant "label" = small uppercase caption (iOS grouped header),
// "title" = 20px semibold with optional right-aligned action.
export default function SectionHeader({ title, subtitle, action, variant = "title", className = "" }) {
  if (variant === "label") {
    return (
      <div className={`mb-1.5 flex items-center justify-between px-1 ${className}`}>
        <h3 className="text-footnote font-normal uppercase tracking-wide text-label-2">{title}</h3>
        {action}
      </div>
    );
  }
  return (
    <div className={`mb-3 flex items-end justify-between gap-3 ${className}`}>
      <div className="min-w-0">
        <h2 className="text-title-2 font-semibold text-label">{title}</h2>
        {subtitle ? <p className="mt-0.5 text-body text-label-2">{subtitle}</p> : null}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  );
}
