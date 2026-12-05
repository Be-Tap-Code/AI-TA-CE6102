import { createContext, useCallback, useContext, useMemo, useRef, useState } from "react";
import Icon from "./Icon";

// App-wide toasts. <ToastProvider> is mounted once in App.jsx.
//   const toast = useToast();
//   toast.success("Đã lưu");   toast.error("Không kết nối được máy chủ");   toast.show({ title, description, tone, duration })
const ToastContext = createContext(null);

const TONE_ICON = {
  success: { icon: "check-circle", cls: "text-success" },
  danger: { icon: "exclamation-circle", cls: "text-danger" },
  warning: { icon: "warning", cls: "text-warning" },
  info: { icon: "info", cls: "text-accent" },
};

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const idRef = useRef(0);

  const dismiss = useCallback((id) => setToasts((list) => list.filter((t) => t.id !== id)), []);

  const show = useCallback(
    ({ title, description, tone = "info", duration = 4000 }) => {
      const id = ++idRef.current;
      setToasts((list) => [...list.slice(-3), { id, title, description, tone }]);
      if (duration) setTimeout(() => dismiss(id), duration);
      return id;
    },
    [dismiss]
  );

  const api = useMemo(
    () => ({
      show,
      dismiss,
      success: (title, description) => show({ title, description, tone: "success" }),
      error: (title, description) => show({ title, description, tone: "danger", duration: 6000 }),
      warning: (title, description) => show({ title, description, tone: "warning" }),
      info: (title, description) => show({ title, description, tone: "info" }),
    }),
    [show, dismiss]
  );

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed inset-x-0 top-3 z-[60] flex flex-col items-center gap-2 px-4 sm:items-end sm:px-6"
      >
        {toasts.map((t) => {
          const { icon, cls } = TONE_ICON[t.tone] ?? TONE_ICON.info;
          return (
            <div
              key={t.id}
              role="status"
              className="material-thick pointer-events-auto flex w-full max-w-sm animate-pop-in items-start gap-2.5 rounded-2xl px-4 py-3 shadow-lg ring-[0.5px] ring-black/[0.08] dark:ring-white/10"
            >
              <Icon name={icon} size={20} className={`mt-px ${cls}`} />
              <div className="min-w-0 flex-1">
                <p className="text-body font-medium text-label">{t.title}</p>
                {t.description ? <p className="text-subhead text-label-2">{t.description}</p> : null}
              </div>
              <button
                type="button"
                aria-label="Đóng"
                onClick={() => dismiss(t.id)}
                className="-mr-1 rounded-full p-1 text-label-3 hover:bg-fill hover:text-label"
              >
                <Icon name="xmark" size={14} />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside <ToastProvider>");
  return ctx;
}
