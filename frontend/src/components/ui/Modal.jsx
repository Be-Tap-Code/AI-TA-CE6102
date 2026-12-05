import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { IconButton } from "./Button";

const FOCUSABLE =
  'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';

// Open modals, innermost last: only the top one reacts to Esc / Tab (confirm dialogs open on top of modals).
const modalStack = [];

const SIZES = {
  sm: "sm:max-w-sm",
  md: "sm:max-w-lg",
  lg: "sm:max-w-2xl",
  xl: "sm:max-w-5xl",
};

// Scrollable modal body with soft fades at the top/bottom edge while there is more content that way,
// so text never looks cut off abruptly at the header / footer divider.
function ScrollBody({ children, hasFooter }) {
  const ref = useRef(null);
  const [edge, setEdge] = useState({ top: false, bottom: false });

  useEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    const update = () => {
      const top = el.scrollTop > 2;
      const bottom = el.scrollHeight - el.clientHeight - el.scrollTop > 2;
      setEdge((p) => (p.top === top && p.bottom === bottom ? p : { top, bottom }));
    };
    update();
    el.addEventListener("scroll", update, { passive: true });
    const ro = new ResizeObserver(update);
    ro.observe(el);
    if (el.firstElementChild) ro.observe(el.firstElementChild);
    return () => {
      el.removeEventListener("scroll", update);
      ro.disconnect();
    };
  }, []);

  const fade = "pointer-events-none absolute inset-x-0 z-10 h-6 transition-opacity duration-150";
  return (
    <div className="relative flex min-h-0 flex-1 flex-col">
      <div ref={ref} className={`thin-scrollbar min-h-0 flex-1 overflow-y-auto px-5 ${
          hasFooter ? "pb-5" : "pb-[max(1.25rem,env(safe-area-inset-bottom))]"
        }`}>
        {children}
      </div>
      <div
        aria-hidden
        className={`${fade} top-0 bg-gradient-to-b from-elevated to-transparent ${edge.top ? "opacity-100" : "opacity-0"}`}
      />
      <div
        aria-hidden
        className={`${fade} bottom-0 bg-gradient-to-t from-elevated to-transparent ${edge.bottom ? "opacity-100" : "opacity-0"}`}
      />
    </div>
  );
}

// Modal / Sheet. Centered card on >=sm screens, bottom sheet on phones. Blur backdrop,
// Esc + backdrop click close (unless dismissible={false}), focus is trapped and restored.
//
//   <Modal open={open} onClose={() => setOpen(false)} title="Thêm môn học"
//          footer={<><Button variant="gray" onClick={close}>Huỷ</Button><Button>Lưu</Button></>}>
//     ...content...
//   </Modal>
//
// `footerTop` renders a strip (typically <FormError/>) pinned above the footer buttons, OUTSIDE the scroll area -
// put form errors there so they are visible wherever the body is scrolled to.
// `bare` removes header/padding so you can lay out the whole panel yourself (e.g. document preview).
// `fullHeight` makes the panel fill ~92vh. `hideClose` drops the corner x (Esc/backdrop still close).
export default function Modal({
  open,
  onClose,
  title,
  description,
  children,
  footer,
  footerTop,
  size = "md",
  dismissible = true,
  bare = false,
  fullHeight = false,
  hideClose = false,
  role = "dialog",
  animation = "animate-sheet-in",
  className = "",
}) {
  const panelRef = useRef(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open) return undefined;
    const previouslyFocused = document.activeElement;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const token = {};
    modalStack.push(token);

    const panel = panelRef.current;
    // Focus set programmatically after a mouse/touch interaction must not draw a focus ring;
    // the ring appears once the user presses a key (Tab, arrows...).
    const keyboardOpened = document.documentElement.dataset.input === "keyboard";
    if (!keyboardOpened && panel) panel.dataset.pointerFocus = "";
    const first = panel?.querySelector("[data-autofocus]") || panel?.querySelector(FOCUSABLE);
    (first || panel)?.focus({ preventScroll: true });

    const onKey = (e) => {
      if (modalStack[modalStack.length - 1] !== token) return;
      if (panel && "pointerFocus" in panel.dataset && e.key !== "Escape" && e.key !== "Enter") {
        delete panel.dataset.pointerFocus;
      }
      if (e.key === "Escape" && dismissible) {
        e.stopPropagation();
        onCloseRef.current?.();
      } else if (e.key === "Tab" && panel) {
        const nodes = [...panel.querySelectorAll(FOCUSABLE)];
        if (nodes.length === 0) {
          e.preventDefault();
          return;
        }
        const firstNode = nodes[0];
        const lastNode = nodes[nodes.length - 1];
        if (e.shiftKey && document.activeElement === firstNode) {
          e.preventDefault();
          lastNode.focus();
        } else if (!e.shiftKey && document.activeElement === lastNode) {
          e.preventDefault();
          firstNode.focus();
        }
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      const at = modalStack.indexOf(token);
      if (at >= 0) modalStack.splice(at, 1);
      document.body.style.overflow = prevOverflow;
      if (previouslyFocused instanceof HTMLElement) previouslyFocused.focus();
    };
  }, [open, dismissible]);

  if (!open) return null;

  return createPortal(
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center sm:p-6">
      <div
        aria-hidden
        onClick={dismissible ? onClose : undefined}
        className="absolute inset-0 animate-fade-in bg-[var(--backdrop)] backdrop-blur-[6px]"
      />
      <div
        ref={panelRef}
        role={role}
        aria-modal="true"
        aria-label={typeof title === "string" ? title : undefined}
        tabIndex={-1}
        className={`relative flex w-full ${animation} flex-col overflow-hidden rounded-t-[20px] bg-elevated shadow-xl outline-none ring-[0.5px] ring-black/[0.08] dark:ring-white/10 sm:rounded-[20px] ${
          SIZES[size]
        } ${fullHeight ? "h-[92vh]" : "max-h-[88vh]"} ${className}`}
      >
        {bare ? (
          children
        ) : (
          <>
            {title || (dismissible && !hideClose) ? (
              <header className="flex shrink-0 items-start justify-between gap-3 px-5 pb-3 pt-5">
                <div className="min-w-0">
                  {title ? (
                    <h2 className="text-title-2 font-semibold text-label">{title}</h2>
                  ) : null}
                  {description ? (
                    <p className="mt-1 text-body text-label-2">{description}</p>
                  ) : null}
                </div>
                {dismissible && !hideClose ? (
                  <IconButton icon="xmark" label="Đóng" size="sm" variant="gray" onClick={onClose} />
                ) : null}
              </header>
            ) : null}
            {children ? (
              <ScrollBody hasFooter={Boolean(footer)}>{children}</ScrollBody>
            ) : (
              <div className="min-h-0 flex-1" />
            )}
            {footer || footerTop ? (
              // Inset hairline + explicit bottom padding (>=16px, grows with the iOS home-indicator inset).
              // NB: do not combine with the `pb-safe` utility - it would zero the bottom padding.
              <footer className="shrink-0 px-5 pb-[max(1rem,env(safe-area-inset-bottom))]">
                {footerTop}
                <div className="flex flex-wrap items-center justify-end gap-2 border-t-[0.5px] border-separator pt-3">
                  {footer}
                </div>
              </footer>
            ) : null}
          </>
        )}
      </div>
    </div>,
    document.body
  );
}
