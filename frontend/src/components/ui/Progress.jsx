// Spinner (iOS-style arc) and ProgressBar (thin, rounded).

export function Spinner({ size = 16, className = "", label }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      className={`inline-block shrink-0 animate-spin ${className}`}
      role={label ? "status" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    >
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.2" strokeWidth="3" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

// value: 0-100, or undefined/null for indeterminate.
// tone: "accent" | "success" | "warning" | "danger"
const TONES = {
  accent: "bg-accent",
  success: "bg-success",
  warning: "bg-warning",
  danger: "bg-danger",
};

export function ProgressBar({ value, tone = "accent", className = "", label }) {
  const indeterminate = value == null;
  const pct = indeterminate ? 40 : Math.max(0, Math.min(100, value));
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={indeterminate ? undefined : Math.round(pct)}
      className={`h-1 w-full overflow-hidden rounded-full bg-fill-2 ${className}`}
    >
      <div
        className={`h-full rounded-full transition-[width] duration-300 ease-out ${TONES[tone]} ${
          indeterminate ? "animate-[indeterminate_1.4s_ease-in-out_infinite]" : ""
        }`}
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}
