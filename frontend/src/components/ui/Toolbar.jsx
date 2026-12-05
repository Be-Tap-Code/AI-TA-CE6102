// Translucent top bar (macOS toolbar / iOS nav bar). Sticks to the top of its scroll container.
//   <Toolbar title="Hỏi đáp" leading={<IconButton .../>} trailing={<Button/>} />
// `children` renders in the centre/left flow instead of `title` when you need custom content.
export default function Toolbar({ title, subtitle, leading, trailing, children, sticky = true, className = "" }) {
  return (
    <div
      className={`material-chrome z-20 flex min-h-[52px] items-center gap-3 border-b-[0.5px] border-separator px-4 py-2 sm:px-6 ${
        sticky ? "sticky top-0" : ""
      } ${className}`}
    >
      {leading}
      <div className="min-w-0 flex-1">
        {children ?? (
          <>
            {title ? <h2 className="truncate text-headline font-semibold text-label">{title}</h2> : null}
            {subtitle ? <p className="truncate text-caption text-label-2">{subtitle}</p> : null}
          </>
        )}
      </div>
      {trailing ? <div className="flex shrink-0 items-center gap-2">{trailing}</div> : null}
    </div>
  );
}
