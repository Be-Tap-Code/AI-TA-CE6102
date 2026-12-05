// Small pill. tone: gray | accent | success | warning | danger | (any sys colour name: blue, green,
// orange, purple, pink, teal, indigo, brown). `dot` adds a coloured leading dot.
const TONES = {
  gray: "bg-fill text-label-2",
  accent: "bg-accent-tint text-accent-text",
  success: "bg-success/15 text-success-text",
  warning: "bg-warning/15 text-warning-text",
  danger: "bg-danger/12 text-danger-text",
  blue: "bg-sys-blue/12 text-sys-blue-text",
  green: "bg-sys-green/12 text-sys-green-text",
  orange: "bg-sys-orange/12 text-sys-orange-text",
  purple: "bg-sys-purple/12 text-sys-purple-text",
  pink: "bg-sys-pink/12 text-sys-pink-text",
  teal: "bg-sys-teal/12 text-sys-teal-text",
  indigo: "bg-sys-indigo/12 text-sys-indigo-text",
  brown: "bg-sys-brown/15 text-sys-brown-text",
};
const DOTS = {
  gray: "bg-label-3",
  accent: "bg-accent",
  success: "bg-success",
  warning: "bg-warning",
  danger: "bg-danger",
  blue: "bg-sys-blue",
  green: "bg-sys-green",
  orange: "bg-sys-orange",
  purple: "bg-sys-purple",
  pink: "bg-sys-pink",
  teal: "bg-sys-teal",
  indigo: "bg-sys-indigo",
  brown: "bg-sys-brown",
};

export default function Badge({ tone = "gray", dot = false, className = "", children, ...rest }) {
  return (
    <span
      {...rest}
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-caption font-medium leading-4 ${
        TONES[tone] ?? TONES.gray
      } ${className}`}
    >
      {dot ? (
        <span aria-hidden className={`h-1.5 w-1.5 rounded-full ${DOTS[tone] ?? DOTS.gray}`} />
      ) : null}
      {children}
    </span>
  );
}
