import { useLayoutEffect, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import Icon from "./Icon";

const FOCUSABLE =
  'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';

// Anchored popover rendered in a portal (never clipped by overflow). Closes on outside click / Esc.
//   const [anchor, setAnchor] = useState(null);       // an element (e.g. event.currentTarget) or null
//   <button onClick={(e) => setAnchor(e.currentTarget)}>...</button>
//   <Popover anchor={anchor} onClose={() => setAnchor(null)} placement="bottom-start" className="w-80 p-4">
//     ...
//   </Popover>
// `anchor` may also be a ref object. Rendered only while `anchor` is truthy.
export function Popover({
  anchor,
  onClose,
  placement = "bottom-start",
  offset = 8,
  className = "",
  children,
  role = "dialog",
  ...rest
}) {
  const el = anchor && "current" in anchor ? anchor.current : anchor;
  const popRef = useRef(null);
  const [pos, setPos] = useState(null);
  const skipRestore = useRef(false);

  useLayoutEffect(() => {
    if (!el || !popRef.current) return undefined;
    const place = () => {
      const a = el.getBoundingClientRect();
      const p = popRef.current.getBoundingClientRect();
      const vw = window.innerWidth;
      const vh = window.innerHeight;
      let vertical = placement.startsWith("top") ? "top" : "bottom";
      if (vertical === "bottom" && a.bottom + offset + p.height > vh && a.top - offset - p.height > 0)
        vertical = "top";
      if (vertical === "top" && a.top - offset - p.height < 0 && a.bottom + offset + p.height <= vh)
        vertical = "bottom";
      let top = vertical === "bottom" ? a.bottom + offset : a.top - offset - p.height;
      let left = placement.endsWith("end") ? a.right - p.width : a.left;
      left = Math.max(8, Math.min(left, vw - p.width - 8));
      top = Math.max(8, Math.min(top, vh - p.height - 8));
      setPos({ top, left, origin: vertical === "bottom" ? "top" : "bottom" });
    };
    place();
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, true);
    return () => {
      window.removeEventListener("resize", place);
      window.removeEventListener("scroll", place, true);
    };
  }, [el, placement, offset]);

  // Keyboard users: move focus into the popover once it is placed, give it back to the trigger on close
  // (not when the user clicked elsewhere).
  const placed = pos != null;
  useEffect(() => {
    if (!el || !placed) return undefined;
    skipRestore.current = false;
    const pop = popRef.current;
    const first = pop?.querySelector("[data-autofocus]") || pop?.querySelector(FOCUSABLE);
    first?.focus({ preventScroll: true });
    return () => {
      const active = document.activeElement;
      if (!skipRestore.current && (!active || active === document.body || pop?.contains(active))) {
        el.focus?.({ preventScroll: true });
      }
    };
  }, [el, placed]);

  useEffect(() => {
    if (!el) return undefined;
    const onDown = (e) => {
      if (popRef.current?.contains(e.target) || el.contains?.(e.target)) return;
      skipRestore.current = true;
      onClose?.();
    };
    const onKey = (e) => {
      if (e.key === "Escape") {
        // Capture phase + stopImmediatePropagation: a popover inside a Modal closes alone; the Modal's own
        // (bubble-phase) Esc handler never sees this keypress.
        e.stopImmediatePropagation();
        onClose?.();
      } else if (e.key === "Tab" && popRef.current?.contains(document.activeElement)) {
        const nodes = [...popRef.current.querySelectorAll(FOCUSABLE)];
        const last = nodes[nodes.length - 1];
        const firstNode = nodes[0];
        if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          firstNode.focus();
        } else if (e.shiftKey && document.activeElement === firstNode) {
          e.preventDefault();
          last.focus();
        }
      } else if (role === "menu" && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
        const items = [...popRef.current.querySelectorAll('[role^="menuitem"]:not(:disabled)')];
        if (!items.length) return;
        e.preventDefault();
        const i = items.indexOf(document.activeElement);
        const next = e.key === "ArrowDown" ? (i + 1) % items.length : (i - 1 + items.length) % items.length;
        items[next].focus();
      }
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey, true);
    };
  }, [el, onClose, role]);

  if (!el) return null;
  return createPortal(
    <div
      ref={popRef}
      role={role}
      {...rest}
      style={{
        position: "fixed",
        top: pos?.top ?? 0,
        left: pos?.left ?? 0,
        visibility: pos ? "visible" : "hidden",
        transformOrigin: pos ? `${pos.origin} left` : undefined,
        maxWidth: "calc(100vw - 16px)",
      }}
      className={`z-50 animate-pop-in rounded-xl bg-elevated shadow-lg ring-[0.5px] ring-black/[0.08] dark:ring-white/10 ${className}`}
    >
      {children}
    </div>,
    document.body
  );
}

// Context menu: items = [{ label, icon?, onClick, destructive?, disabled? } | "separator"]
//   <Menu anchor={anchor} onClose={...} items={[...]} />
export function Menu({ anchor, onClose, items, placement = "bottom-end" }) {
  return (
    <Popover anchor={anchor} onClose={onClose} placement={placement} role="menu" className="min-w-[200px] p-1">
      {items.map((item, i) =>
        item === "separator" ? (
          <div key={i} className="my-1 h-px bg-separator" />
        ) : (
          <button
            key={i}
            type="button"
            role="menuitem"
            disabled={item.disabled}
            onClick={() => {
              onClose?.();
              item.onClick?.();
            }}
            className={`flex w-full items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-left text-body transition-colors hover:bg-accent hover:text-on-accent disabled:opacity-40 disabled:hover:bg-transparent ${
              item.destructive ? "text-danger-text hover:!text-white hover:!bg-danger" : "text-label"
            }`}
          >
            {item.icon ? <Icon name={item.icon} size={16} /> : null}
            {item.label}
          </button>
        )
      )}
    </Popover>
  );
}
