import { forwardRef } from "react";
import Icon from "./Icon";
import { Spinner } from "./Progress";

// Variants (iOS button styles):
//   primary     filled accent            (main action, one per view)
//   tinted      accent text on tinted bg (secondary action)
//   gray        neutral filled           (neutral action, toolbar-ish)
//   plain       text only                (tertiary / inline)
//   destructive filled red
//   destructive-plain  red text          (e.g. "Xoá")
const VARIANTS = {
  primary:
    "bg-accent text-on-accent shadow-xs hover:bg-accent-hover active:brightness-95 disabled:bg-fill-2 disabled:text-label-3 disabled:shadow-none",
  tinted:
    "bg-accent-tint text-accent-text hover:bg-accent/20 active:bg-accent/25 disabled:bg-fill disabled:text-label-3",
  gray: "bg-fill text-label hover:bg-fill-2 active:bg-fill-3 disabled:text-label-3",
  plain:
    "bg-transparent text-accent-text hover:bg-accent-tint active:bg-accent/20 disabled:text-label-3 disabled:hover:bg-transparent",
  destructive:
    "bg-danger text-white shadow-xs focus-visible:outline-danger/50 hover:brightness-95 active:brightness-90 disabled:bg-fill-2 disabled:text-label-3 disabled:shadow-none",
  "destructive-plain":
    "bg-transparent text-danger-text focus-visible:outline-danger/50 hover:bg-danger/10 active:bg-danger/15 disabled:text-label-3 disabled:hover:bg-transparent",
};

const SIZES = {
  sm: "h-7 gap-1 rounded-lg px-2.5 text-subhead",
  md: "h-9 gap-1.5 rounded-[10px] px-3.5 text-body",
  lg: "h-11 gap-2 rounded-xl px-5 text-callout",
};

const ICON_SIZE = { sm: 14, md: 16, lg: 18 };

// Phones: grow the tap target of small controls to >= 44px with an invisible hit area
// (no layout change). Needs a positioned element; skip `relative` if the caller already positions it.
const HIT_AREA = {
  sm: "max-sm:after:absolute max-sm:after:-inset-2 max-sm:after:content-['']",
  md: "max-sm:after:absolute max-sm:after:-inset-1 max-sm:after:content-['']",
  lg: "",
};
const POSITIONED = /(^|\s)(relative|absolute|fixed|sticky)(\s|$)/;
const hit = (size, className) =>
  `${HIT_AREA[size] ?? ""} ${HIT_AREA[size] && !POSITIONED.test(className) ? "relative" : ""}`;

const Button = forwardRef(function Button(
  {
    variant = "primary",
    size = "md",
    icon,
    iconRight,
    loading = false,
    fullWidth = false,
    className = "",
    children,
    disabled,
    type = "button",
    as: Tag = "button",
    ...rest
  },
  ref
) {
  const isDisabled = disabled || loading;
  return (
    <Tag
      ref={ref}
      type={Tag === "button" ? type : undefined}
      disabled={Tag === "button" ? isDisabled : undefined}
      aria-busy={loading || undefined}
      aria-disabled={Tag !== "button" && isDisabled ? true : undefined}
      className={`inline-flex shrink-0 select-none items-center justify-center whitespace-nowrap font-medium transition duration-150 ease-out active:scale-[0.98] ${
        VARIANTS[variant]
      } ${SIZES[size]} ${hit(size, className)} ${fullWidth ? "w-full" : ""} ${className}`}
      {...rest}
    >
      {loading ? (
        <Spinner size={ICON_SIZE[size]} />
      ) : icon ? (
        <Icon name={icon} size={ICON_SIZE[size]} />
      ) : null}
      {children}
      {iconRight && !loading ? <Icon name={iconRight} size={ICON_SIZE[size]} /> : null}
    </Tag>
  );
});

export default Button;

// Square/circular icon-only button. `label` is REQUIRED (aria-label + tooltip).
const ICON_BTN_VARIANTS = {
  plain: "text-label-2 hover:bg-fill hover:text-label active:bg-fill-2",
  tinted: "bg-accent-tint text-accent-text hover:bg-accent/20",
  gray: "bg-fill text-label-2 hover:bg-fill-2 hover:text-label",
  primary: "bg-accent text-on-accent hover:bg-accent-hover shadow-xs",
  danger: "text-label-2 hover:bg-danger/10 hover:text-danger-text",
};
const ICON_BTN_SIZES = {
  sm: "h-7 w-7",
  md: "h-9 w-9",
  lg: "h-11 w-11",
};

export const IconButton = forwardRef(function IconButton(
  { icon, label, variant = "plain", size = "md", round = true, className = "", type = "button", ...rest },
  ref
) {
  return (
    <button
      ref={ref}
      type={type}
      aria-label={label}
      title={label}
      className={`inline-flex shrink-0 items-center justify-center transition duration-150 ease-out active:scale-95 disabled:text-label-4 disabled:hover:bg-transparent ${
        round ? "rounded-full" : "rounded-lg"
      } ${ICON_BTN_VARIANTS[variant]} ${ICON_BTN_SIZES[size]} ${hit(size, className)} ${className}`}
      {...rest}
    >
      <Icon name={icon} size={size === "sm" ? 15 : size === "lg" ? 20 : 17} />
    </button>
  );
});
