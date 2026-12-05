import Icon from "./Icon";

// Inline message strip for errors / notices (replaces ad-hoc `text-accent` error paragraphs).
//   <Banner tone="danger">Không tải được dữ liệu</Banner>
const TONES = {
  danger: { cls: "bg-danger/10 text-danger-text", icon: "exclamation-circle" },
  warning: { cls: "bg-warning/12 text-warning-text", icon: "warning" },
  success: { cls: "bg-success/12 text-success-text", icon: "check-circle" },
  info: { cls: "bg-accent-tint text-accent-text", icon: "info" },
};

export default function Banner({ tone = "info", icon, action, className = "", children, ...rest }) {
  const t = TONES[tone] ?? TONES.info;
  return (
    <div
      role={tone === "danger" ? "alert" : "status"}
      {...rest}
      className={`flex items-start gap-2.5 rounded-xl px-3.5 py-2.5 text-subhead ${t.cls} ${className}`}
    >
      <Icon name={icon ?? t.icon} size={17} className="mt-px" />
      <div lang="vi" className="text-justified min-w-0 flex-1 leading-snug">{children}</div>
      {action}
    </div>
  );
}
