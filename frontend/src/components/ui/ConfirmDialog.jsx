import Banner from "./Banner";
import Button from "./Button";
import Modal from "./Modal";

// iOS-style alert / action sheet for confirmations.
//
//   <ConfirmDialog open={open} destructive title="Xoá môn học?" subject={subject.name}
//                  message="Hành động này không thể hoàn tác." confirmLabel="Xoá"
//                  loading={deleting} error={error} onConfirm={doDelete} onCancel={close} />
//
// - Destructive confirms focus "Huỷ" first (like iOS); others focus the confirm button.
//   Enter activates whichever button has focus, so Enter confirms only from the confirm button.
// - `subject` is the named thing being acted on: shown quoted, semibold, clamped to 2 lines.
// - While `loading` the dialog cannot be dismissed. `error` renders inside the dialog.
// - Desktop: centered card, buttons right-aligned. Phones: bottom sheet, equal-width halves.
export default function ConfirmDialog({
  open,
  title,
  message,
  subject,
  children,
  confirmLabel = "Xác nhận",
  cancelLabel = "Huỷ",
  destructive = false,
  loading = false,
  error = "",
  onConfirm,
  onCancel,
}) {
  const close = () => {
    if (!loading) onCancel?.();
  };
  return (
    <Modal
      open={open}
      onClose={close}
      title={title}
      bare
      role="alertdialog"
      animation="max-sm:animate-sheet-in sm:animate-pop-in"
      className="sm:max-w-[420px]! max-sm:rounded-b-none"
    >
      <div className="px-6 pb-2 pt-6 max-sm:px-5">
        <h2 className="text-balance text-[20px] font-semibold leading-[1.25] tracking-[-0.01em] text-label">
          {title}
        </h2>
        {subject ? (
          <div className="mt-3 rounded-[10px] bg-fill px-3 py-2" title={subject}>
            <p className="line-clamp-2 break-words text-body font-semibold leading-snug text-label">
              {`“${subject}”`}
            </p>
          </div>
        ) : null}
        {message ? (
          <p className="mt-3 text-pretty text-body leading-[1.45] text-label-2">{message}</p>
        ) : null}
        {children ? <div className="mt-3 text-body leading-[1.45] text-label-2">{children}</div> : null}
        {error ? (
          <Banner tone="danger" className="mt-3">
            {error}
          </Banner>
        ) : null}
      </div>
      <div className="flex shrink-0 gap-3 px-6 pb-6 pt-4 max-sm:px-5 max-sm:pb-[max(1.25rem,env(safe-area-inset-bottom))] sm:justify-end">
        <Button
          variant="gray"
          size="lg"
          className="max-sm:flex-1 sm:min-w-24 sm:h-10 sm:text-body"
          disabled={loading}
          onClick={close}
          data-autofocus={destructive ? "" : undefined}
        >
          {cancelLabel}
        </Button>
        <Button
          variant={destructive ? "destructive" : "primary"}
          size="lg"
          className="max-sm:flex-1 sm:min-w-24 sm:h-10 sm:text-body"
          loading={loading}
          onClick={onConfirm}
          data-autofocus={destructive ? undefined : ""}
        >
          {confirmLabel}
        </Button>
      </div>
    </Modal>
  );
}
