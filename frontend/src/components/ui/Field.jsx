import { forwardRef, useId } from "react";
import Icon from "./Icon";

const CONTROL =
  "w-full rounded-[10px] bg-fill text-label placeholder:text-label-3 outline-none ring-0 transition duration-150 " +
  "border border-transparent hover:bg-fill-2 focus:border-accent focus:bg-surface focus:shadow-[0_0_0_3px_color-mix(in_srgb,var(--color-accent)_25%,transparent)] " +
  "disabled:opacity-50 aria-[invalid=true]:border-danger aria-[invalid=true]:bg-danger/5";

// Phones: 44px tall and 16px text (iOS Safari zooms the page on focus when text is smaller).
const SIZE = {
  sm: "h-11 px-2.5 text-subhead max-sm:text-[16px] sm:h-8",
  md: "h-11 px-3 text-body max-sm:text-[16px] sm:h-10",
  lg: "h-12 px-4 text-callout",
};

// Label + control + hint/error wrapper used by TextField / Select / TextArea. Use directly for custom controls.
export function Field({ label, hint, error, htmlFor, className = "", children }) {
  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      {label ? (
        <label htmlFor={htmlFor} className="px-0.5 text-subhead font-medium text-label-2">
          {label}
        </label>
      ) : null}
      {children}
      {error ? (
        <p className="px-0.5 text-caption text-danger-text" role="alert">
          {error}
        </p>
      ) : hint ? (
        <p className="px-0.5 text-caption text-label-2">{hint}</p>
      ) : null}
    </div>
  );
}

// <TextField label="Tên môn" value onChange placeholder error hint icon="search" size="md" />
export const TextField = forwardRef(function TextField(
  { label, hint, error, icon, size = "md", className = "", inputClassName = "", id, ...rest },
  ref
) {
  const auto = useId();
  const inputId = id || auto;
  return (
    <Field label={label} hint={hint} error={error} htmlFor={inputId} className={className}>
      <div className="relative">
        {icon ? (
          <Icon
            name={icon}
            size={16}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-label-3"
          />
        ) : null}
        <input
          ref={ref}
          id={inputId}
          aria-invalid={error ? true : undefined}
          className={`${CONTROL} ${SIZE[size]} ${icon ? "pl-9" : ""} ${inputClassName}`}
          {...rest}
        />
      </div>
    </Field>
  );
});

export const SearchField = forwardRef(function SearchField(props, ref) {
  return <TextField ref={ref} icon="search" type="search" placeholder="Tìm kiếm" {...props} />;
});

export const TextArea = forwardRef(function TextArea(
  { label, hint, error, className = "", rows = 4, id, ...rest },
  ref
) {
  const auto = useId();
  const inputId = id || auto;
  return (
    <Field label={label} hint={hint} error={error} htmlFor={inputId} className={className}>
      <textarea
        ref={ref}
        id={inputId}
        rows={rows}
        aria-invalid={error ? true : undefined}
        className={`${CONTROL} resize-y px-3 py-2 text-body max-sm:text-[16px]`}
        {...rest}
      />
    </Field>
  );
});

// Native <select> with iOS styling. Children are regular <option>s.
export const Select = forwardRef(function Select(
  { label, hint, error, size = "md", className = "", selectClassName = "", id, children, ...rest },
  ref
) {
  const auto = useId();
  const selectId = id || auto;
  return (
    <Field label={label} hint={hint} error={error} htmlFor={selectId} className={className}>
      <div className="relative">
        <select
          ref={ref}
          id={selectId}
          aria-invalid={error ? true : undefined}
          className={`${CONTROL} ${SIZE[size]} appearance-none pr-8 ${selectClassName}`}
          {...rest}
        >
          {children}
        </select>
        <Icon
          name="chevron-up-down"
          size={14}
          strokeWidth={2}
          className="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-label-3"
        />
      </div>
    </Field>
  );
});
