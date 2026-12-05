import { useId } from "react";
import Icon from "./Icon";

// iOS segmented control with a sliding thumb. Equal-width segments separated by a 2px gap (4px when stacked).
//   <SegmentedControl value={v} onChange={setV} options={[{value:"month",label:"Tháng"}, ...]} />
// option: { value, label?, icon?, ariaLabel?, count? }. Icon-only options need ariaLabel.
// `count` renders a small pill INSIDE the segment (never inline in `label`, which would widen it).
// `stacked`: icon (+count) above a short label, min 56px tall - use for 3+ labelled tabs in a narrow panel.
// Inline labels never wrap (ellipsis); stacked labels may wrap to 2 lines as a last resort.
export default function SegmentedControl({
  options,
  value,
  onChange,
  size = "md",
  fullWidth = false,
  stacked = false,
  className = "",
  "aria-label": ariaLabel,
}) {
  const name = useId();
  const index = Math.max(
    0,
    options.findIndex((o) => o.value === value)
  );
  const n = options.length;
  // Phones get a 44px touch target; >= sm uses the compact macOS/iOS sizes.
  const h = stacked
    ? "min-h-14 text-caption"
    : size === "sm"
      ? "h-11 text-subhead sm:h-7"
      : "h-11 text-body sm:h-8";
  const GAP = stacked ? 4 : 2; // px between segments

  const onKeyDown = (e) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    const dir = e.key === "ArrowRight" ? 1 : -1;
    const next = options[(index + dir + n) % n];
    onChange(next.value);
    // move focus to the newly selected radio
    const group = e.currentTarget;
    requestAnimationFrame(() => group.querySelector('[aria-checked="true"]')?.focus());
  };

  return (
    <div
      role="radiogroup"
      aria-label={ariaLabel}
      onKeyDown={onKeyDown}
      className={`relative inline-grid rounded-[9px] bg-fill p-0.5 ${h} ${
        fullWidth ? "w-full" : ""
      } ${className}`}
      style={{ gridTemplateColumns: `repeat(${n}, minmax(0, 1fr))`, columnGap: GAP }}
    >
      <span
        aria-hidden
        className="pointer-events-none absolute inset-y-0.5 left-0.5 rounded-[7px] bg-surface shadow-sm ring-[0.5px] ring-black/5 transition-transform duration-250 ease-[var(--ease-spring)] dark:bg-surface-3 dark:ring-white/10"
        style={{
          width: `calc((100% - 4px - ${(n - 1) * GAP}px) / ${n})`,
          transform: `translateX(calc(${index * 100}% + ${index * GAP}px))`,
        }}
      />
      {options.map((o) => {
        const active = o.value === value;
        return (
          <button
            key={o.value}
            type="button"
            role="radio"
            name={name}
            aria-checked={active}
            aria-label={o.ariaLabel}
            tabIndex={active ? 0 : -1}
            onClick={() => onChange(o.value)}
            className={`relative z-10 flex min-w-0 items-center justify-center rounded-[7px] font-medium transition-colors duration-150 focus-visible:outline-offset-[-2px] after:absolute after:inset-x-0 after:-inset-y-0.5 after:content-[''] ${
              stacked ? "flex-col gap-0.5 px-1.5" : "gap-1.5 px-3"
            } ${active ? "text-label" : "text-label-2 hover:text-label"}`}
          >
            <span className={`flex min-w-0 max-w-full items-center justify-center gap-1 ${stacked ? "" : "gap-1.5"}`}>
              {o.icon ? <Icon name={o.icon} size={stacked ? 18 : size === "sm" ? 14 : 16} className="shrink-0" /> : null}
              {stacked && o.count > 0 ? <Count n={o.count} /> : null}
              {!stacked && o.label != null ? <span className="min-w-0 truncate whitespace-nowrap">{o.label}</span> : null}
              {!stacked && o.count > 0 ? <Count n={o.count} /> : null}
            </span>
            {stacked && o.label != null ? (
              <span className="line-clamp-2 max-w-full text-center leading-4">{o.label}</span>
            ) : null}
          </button>
        );
      })}
    </div>
  );
}

function Count({ n }) {
  return (
    <span className="inline-flex h-4 min-w-4 shrink-0 items-center justify-center rounded-full bg-fill-2 px-1 text-[11px] font-semibold leading-none tabular-nums text-label-2">
      {n > 99 ? "99+" : n}
    </span>
  );
}
