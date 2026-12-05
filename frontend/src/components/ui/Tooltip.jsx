// Lightweight CSS tooltip (hover / keyboard focus). Not portaled: avoid inside overflow-hidden parents.
//   <Tooltip label="Sao chép"><IconButton .../></Tooltip>
export default function Tooltip({ label, side = "top", children, className = "" }) {
  const pos =
    side === "bottom"
      ? "top-full mt-1.5 left-1/2 -translate-x-1/2"
      : side === "right"
        ? "left-full ml-2 top-1/2 -translate-y-1/2"
        : "bottom-full mb-1.5 left-1/2 -translate-x-1/2";
  return (
    <span className={`group/tip relative inline-flex ${className}`}>
      {children}
      <span
        role="tooltip"
        className={`pointer-events-none absolute z-50 whitespace-nowrap rounded-md bg-label px-2 py-1 text-caption font-medium text-bg opacity-0 shadow-md transition-opacity delay-0 duration-150 group-hover/tip:opacity-100 group-hover/tip:delay-500 group-focus-within/tip:opacity-100 ${pos}`}
      >
        {label}
      </span>
    </span>
  );
}
