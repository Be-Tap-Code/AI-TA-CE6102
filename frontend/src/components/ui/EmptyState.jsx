import Icon from "./Icon";

// Centered placeholder. <EmptyState icon="calendar" title="Chưa có năm học" description="..." action={<Button/>} />
export default function EmptyState({ icon, title, description, action, compact = false, className = "" }) {
  return (
    <div
      className={`flex flex-col items-center justify-center text-center ${
        compact ? "gap-2 py-8" : "gap-3 py-16"
      } ${className}`}
    >
      {icon ? (
        <span className="mb-1 flex h-14 w-14 items-center justify-center rounded-2xl bg-fill text-label-3">
          <Icon name={icon} size={28} strokeWidth={1.4} />
        </span>
      ) : null}
      {title ? <h3 className="text-headline font-semibold text-label">{title}</h3> : null}
      {description ? <p lang="vi" className="text-justified text-justified-center max-w-sm text-body text-label-2">{description}</p> : null}
      {action ? <div className="mt-2">{action}</div> : null}
    </div>
  );
}
