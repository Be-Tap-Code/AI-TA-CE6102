import Icon from "./Icon";

// Card: rounded surface. `padded` adds 16/20px padding. `interactive` adds hover/press.
export function Card({ as: Tag = "div", padded = false, interactive = false, className = "", ...rest }) {
  return (
    <Tag
      className={`rounded-xl bg-surface shadow-xs ring-[0.5px] ring-black/[0.06] dark:ring-white/[0.08] ${
        padded ? "p-4 sm:p-5" : ""
      } ${interactive ? "cursor-pointer transition duration-150 hover:shadow-md active:scale-[0.995]" : ""} ${className}`}
      {...rest}
    />
  );
}

// iOS inset-grouped list. Optional `header` (uppercase caption above) and `footer` (explanatory text below).
//   <GroupedList header="Năm học" footer="...">
//     <ListRow icon="calendar" title="2025-2026" detail="2 kỳ" chevron onClick={...} />
//   </GroupedList>
// Hairline separators are drawn between direct children automatically (inset past the icon when
// the row has one is NOT attempted -- separators span the full row, which reads cleanly on the web).
export function GroupedList({ header, footer, children, className = "" }) {
  return (
    <section className={className}>
      {header ? (
        <h3 className="mb-1.5 px-4 text-footnote font-normal uppercase tracking-wide text-label-2">
          {header}
        </h3>
      ) : null}
      <div className="overflow-hidden rounded-xl bg-surface shadow-xs ring-[0.5px] ring-black/[0.06] dark:ring-white/[0.08] [&>*+*]:border-t-[0.5px] [&>*+*]:border-separator">
        {children}
      </div>
      {footer ? <p className="mt-1.5 px-4 text-footnote text-label-2">{footer}</p> : null}
    </section>
  );
}

// One row in a GroupedList (or standalone).
// Props: icon (name) + iconTint (sys colour name, e.g. "blue") for the rounded-square Settings-style
// glyph; title; subtitle; detail (right side secondary text); trailing (node); chevron;
// onClick / to-style via `as` (e.g. as={Link} to="/x"); selected; destructive; wrap (let the title wrap
// instead of truncating).
export function ListRow({
  as: Tag,
  icon,
  iconTint = "blue",
  leading,
  title,
  subtitle,
  detail,
  trailing,
  chevron = false,
  selected = false,
  destructive = false,
  wrap = false,
  onClick,
  className = "",
  children,
  ...rest
}) {
  const interactive = Boolean(onClick || Tag);
  const Component = Tag || (onClick ? "button" : "div");
  const props = Component === "button" ? { type: "button" } : {};
  return (
    <Component
      onClick={onClick}
      {...props}
      className={`flex min-h-[44px] w-full items-center gap-3 px-4 py-2.5 text-left transition-colors duration-150 ${
        interactive ? "hover:bg-fill active:bg-fill-2" : ""
      } ${selected ? "bg-accent-tint" : ""} ${className}`}
      {...rest}
    >
      {leading ??
        (icon ? (
          <span
            className="flex h-[30px] w-[30px] shrink-0 items-center justify-center rounded-[8px] text-white"
            style={{ backgroundColor: `var(--color-sys-${iconTint})` }}
          >
            <Icon name={icon} size={17} />
          </span>
        ) : null)}
      <span className="min-w-0 flex-1">
        <span
          className={`block text-body ${wrap ? "" : "truncate"} ${destructive ? "text-danger-text" : "text-label"}`}
        >
          {title}
        </span>
        {subtitle ? <span className="block truncate text-subhead text-label-2">{subtitle}</span> : null}
        {children}
      </span>
      {detail != null ? (
        <span className="shrink-0 text-body text-label-2">{detail}</span>
      ) : null}
      {trailing}
      {chevron ? <Icon name="chevron-right" size={14} className="shrink-0 text-label-3" strokeWidth={2} /> : null}
    </Component>
  );
}
