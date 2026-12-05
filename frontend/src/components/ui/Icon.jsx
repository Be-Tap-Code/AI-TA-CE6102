// SF-Symbols-like stroke icon set (24x24 grid, round caps/joins).
// Usage: <Icon name="trash" size={18} />  ·  filled variants: <Icon name="play" filled />

const circle = (cx, cy, r) => <circle cx={cx} cy={cy} r={r} />;

const DOC = "M7 3h6.5L19 8.5V19a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z";
const DOC_FOLD = "M13.5 3v5.5H19";

const PATHS = {
  calendar: (
    <>
      <rect x="3.5" y="5" width="17" height="15.5" rx="3" />
      <path d="M3.5 10h17M8 3v4M16 3v4" />
    </>
  ),
  chat: <path d="M5 5h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-6.5L8 20.5V17H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z" />,
  gear: (
    <>
      <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z" />
      {circle(12, 12, 3)}
    </>
  ),
  trash: (
    <path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4.5A1.5 1.5 0 0 1 10.5 3h3A1.5 1.5 0 0 1 15 4.5V7" />
  ),
  xmark: <path d="M6 6l12 12M18 6L6 18" />,
  "xmark-circle": (
    <>
      {circle(12, 12, 9)}
      <path d="M9.2 9.2l5.6 5.6M14.8 9.2l-5.6 5.6" />
    </>
  ),
  "chevron-right": <path d="M9 5l7 7-7 7" />,
  "chevron-left": <path d="M15 5l-7 7 7 7" />,
  "chevron-down": <path d="M5 9l7 7 7-7" />,
  "chevron-up": <path d="M5 15l7-7 7 7" />,
  "chevron-up-down": <path d="M8 9.5l4-4 4 4M8 14.5l4 4 4-4" />,
  plus: <path d="M12 5v14M5 12h14" />,
  minus: <path d="M5 12h14" />,
  locate: (
    <>
      {circle(12, 12, 6.5)}
      {circle(12, 12, 1.6)}
      <path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3" />
    </>
  ),
  "arrow-right": <path d="M4 12h16M13 5l7 7-7 7" />,
  "arrow-left": <path d="M20 12H4M11 5l-7 7 7 7" />,
  "arrow-up": <path d="M12 19V5M5.5 11.5L12 5l6.5 6.5" />,
  warning: (
    <>
      <path d="M10.3 4.6L2.9 17.4a2 2 0 0 0 1.7 3h14.8a2 2 0 0 0 1.7-3L13.7 4.6a2 2 0 0 0-3.4 0z" />
      <path d="M12 9.5v4M12 17h.01" />
    </>
  ),
  "exclamation-circle": (
    <>
      {circle(12, 12, 9)}
      <path d="M12 7.5v5M12 16h.01" />
    </>
  ),
  info: (
    <>
      {circle(12, 12, 9)}
      <path d="M12 11v5M12 8h.01" />
    </>
  ),
  check: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  "check-circle": (
    <>
      {circle(12, 12, 9)}
      <path d="M8 12.5l2.7 2.7L16 9.5" />
    </>
  ),
  slides: (
    <>
      <rect x="3" y="4.5" width="18" height="12" rx="2.5" />
      <path d="M8 20.5h8M12 16.5v4" />
    </>
  ),
  doc: (
    <>
      <path d={DOC} />
      <path d={DOC_FOLD} />
    </>
  ),
  "doc-text": (
    <>
      <path d={DOC} />
      <path d={DOC_FOLD} />
      <path d="M8.5 13h7M8.5 16.5h5" />
    </>
  ),
  "doc-pdf": (
    <>
      <path d={DOC} />
      <path d={DOC_FOLD} />
      <path d="M8.5 17v-4.5h1.4a1.4 1.4 0 0 1 0 2.8H8.5" />
    </>
  ),
  "doc-audio": (
    <>
      <path d={DOC} />
      <path d={DOC_FOLD} />
      <path d="M10.5 17.5v-5l4-1v5" />
      {circle(9.3, 17.5, 1.2)}
      {circle(13.3, 16.5, 1.2)}
    </>
  ),
  "doc-upload": (
    <>
      <path d={DOC} />
      <path d={DOC_FOLD} />
      <path d="M12 17.5v-5M9.7 14.8L12 12.5l2.3 2.3" />
    </>
  ),
  "upload-cloud": (
    <>
      <path d="M7 18a4.5 4.5 0 0 1-.6-8.96A6 6 0 0 1 18 9.5a4 4 0 0 1-.5 8.5" />
      <path d="M12 20v-8M9 14.5l3-3 3 3" />
    </>
  ),
  globe: (
    <>
      {circle(12, 12, 9)}
      <path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z" />
    </>
  ),
  sparkles: (
    <>
      <path d="M11 3.5l1.9 5.6 5.6 1.9-5.6 1.9L11 18.5l-1.9-5.6L3.5 11l5.6-1.9z" />
      <path d="M19 15.5v4M17 17.5h4" />
    </>
  ),
  refresh: (
    <path d="M20 11a8 8 0 0 0-14.3-4.5L4 8.5M4 4v4.5h4.5M4 13a8 8 0 0 0 14.3 4.5L20 15.5M20 20v-4.5h-4.5" />
  ),
  restart: <path d="M4 12a8 8 0 1 0 2.5-5.8L4 8.5M4 4v4.5h4.5" />,
  mic: (
    <>
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" />
    </>
  ),
  copy: (
    <>
      <rect x="8.5" y="8.5" width="12" height="12" rx="2.5" />
      <path d="M15.5 8.5V6A2.5 2.5 0 0 0 13 3.5H6A2.5 2.5 0 0 0 3.5 6v7A2.5 2.5 0 0 0 6 15.5h2.5" />
    </>
  ),
  eye: (
    <>
      <path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z" />
      {circle(12, 12, 3)}
    </>
  ),
  sun: (
    <>
      {circle(12, 12, 4)}
      <path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4" />
    </>
  ),
  moon: <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" />,
  "circle-half": (
    <>
      {circle(12, 12, 9)}
      <path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" />
    </>
  ),
  note: (
    <>
      <path d="M5 4h14a1 1 0 0 1 1 1v9l-6 6H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z" />
      <path d="M20 14h-5a1 1 0 0 0-1 1v5" />
    </>
  ),
  play: <path d="M8 5.6v12.8a.8.8 0 0 0 1.2.7l10-6.4a.8.8 0 0 0 0-1.4L9.2 4.9A.8.8 0 0 0 8 5.6z" />,
  pause: (
    <>
      <rect x="6.5" y="4.5" width="4" height="15" rx="1.2" />
      <rect x="13.5" y="4.5" width="4" height="15" rx="1.2" />
    </>
  ),
  stop: <rect x="5.5" y="5.5" width="13" height="13" rx="2.5" />,
  "play-circle": (
    <>
      {circle(12, 12, 9)}
      <path d="M10 8.7v6.6l5.4-3.3z" />
    </>
  ),
  pencil: (
    <>
      <path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L8 19l-4 1z" />
      <path d="M14.5 6.5l3 3" />
    </>
  ),
  history: (
    <>
      <path d="M3.5 12a8.5 8.5 0 1 0 2.6-6.1L3.5 8.5" />
      <path d="M3.5 4v4.5H8M12 7.5V12l3 2" />
    </>
  ),
  clock: (
    <>
      {circle(12, 12, 9)}
      <path d="M12 7v5l3 2" />
    </>
  ),
  "graduation-cap": (
    <>
      <path d="M2.5 9.5L12 5l9.5 4.5L12 14z" />
      <path d="M6.5 11.5V16c0 1.4 2.5 3 5.5 3s5.5-1.6 5.5-3v-4.5M21.5 9.5V15" />
    </>
  ),
  filter: <path d="M4 7h16M7 12h10M10 17h4" />,
  external: <path d="M14 4h6v6M20 4l-8.5 8.5M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4" />,
  home: <path d="M4 11l8-7 8 7M6 9.5V19a1 1 0 0 0 1 1h3.5v-5h3v5H17a1 1 0 0 0 1-1V9.5" />,
  search: (
    <>
      {circle(11, 11, 6.5)}
      <path d="M16 16l4.5 4.5" />
    </>
  ),
  ellipsis: (
    <>
      {circle(6, 12, 1.1)}
      {circle(12, 12, 1.1)}
      {circle(18, 12, 1.1)}
    </>
  ),
  sidebar: (
    <>
      <rect x="3" y="4.5" width="18" height="15" rx="3" />
      <path d="M9.5 4.5v15" />
    </>
  ),
  book: (
    <>
      <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z" />
      <path d="M4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5" />
    </>
  ),
  waveform: <path d="M4 10v4M8 6v12M12 3v18M16 8v8M20 11v2" />,
  folder: <path d="M3 7a2 2 0 0 1 2-2h4l2 2.5h8a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />,
  "square-stack": (
    <>
      <rect x="7" y="3.5" width="13.5" height="13.5" rx="3" />
      <path d="M17 20.5H6.5A3 3 0 0 1 3.5 17.5V7" />
    </>
  ),
  // Review ("Ôn tập") set
  review: (
    <>
      <rect x="3.5" y="6" width="13" height="14" rx="2.5" />
      <path d="M7.5 6V5a2.5 2.5 0 0 1 2.5-2.5h7.5A2.5 2.5 0 0 1 20 5v9.5a2.5 2.5 0 0 1-1 2" />
      <path d="M7.5 11.5h5.5M7.5 15h3" />
    </>
  ),
  flag: <path d="M5.5 21V4M5.5 4.5h11l-2 4 2 4h-11" />,
  bolt: <path d="M13 2.5L5 13.5h6l-1 8 8-11h-6z" />,
  undo: <path d="M9 7L4.5 11.5 9 16M4.5 11.5H15a4.5 4.5 0 0 1 0 9h-3" />,
  keyboard: (
    <>
      <rect x="2.5" y="6" width="19" height="12" rx="2.5" />
      <path d="M6.5 10h.01M10 10h.01M14 10h.01M17.5 10h.01M8 14.5h8" />
    </>
  ),
  ban: (
    <>
      {circle(12, 12, 8.5)}
      <path d="M6 6l12 12" />
    </>
  ),
  chart: (
    <>
      <path d="M4 20V4M4 20h16" />
      <path d="M8 16v-4M12 16V8M16 16v-6" />
    </>
  ),
  trend: <path d="M3.5 17l6-6 4 4 7-8M15 7h5.5v5.5" />,
  lightbulb: (
    <>
      <path d="M9 18h6M10 21h4" />
      <path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z" />
    </>
  ),
  target: (
    <>
      {circle(12, 12, 9)}
      {circle(12, 12, 5)}
      {circle(12, 12, 1.2)}
    </>
  ),
};

const FILLED_BY_DEFAULT = new Set(["ellipsis", "play", "pause", "stop"]);

export const ICON_NAMES = Object.keys(PATHS);

export default function Icon({
  name,
  size = 18,
  strokeWidth = 1.6,
  filled,
  className = "",
  title,
  ...rest
}) {
  const glyph = PATHS[name];
  if (!glyph) return null;
  const fill = filled ?? FILLED_BY_DEFAULT.has(name);
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill={fill ? "currentColor" : "none"}
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden={title ? undefined : true}
      role={title ? "img" : undefined}
      aria-label={title}
      className={`inline-block shrink-0 ${className}`}
      {...rest}
    >
      {title ? <title>{title}</title> : null}
      {glyph}
    </svg>
  );
}
