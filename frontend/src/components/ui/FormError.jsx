import { useEffect, useRef } from "react";
import Banner from "./Banner";

// Error / notice strip for forms that live in a scrolling sheet. Render it OUTSIDE the scroll area,
// right above the action buttons (Modal `footerTop`), so it is visible wherever the user has scrolled to.
// The Banner carries role=alert, so screen readers announce the text when it appears.
//   <Modal footerTop={<FormError error={error} />} ...>
// `error` = string | null. `tone` defaults to danger; use "warning" for "could not save, but nothing is lost".
export default function FormError({ error, tone = "danger", action, className = "" }) {
  const ref = useRef(null);
  useEffect(() => {
    // A new message while the strip is off-screen (page-level use): bring it into view.
    if (error) ref.current?.scrollIntoView?.({ block: "nearest" });
  }, [error]);
  return (
    <div ref={ref} data-form-error className={`${error ? "mb-3" : ""} ${className}`}>
      {error ? (
        <Banner tone={tone} action={action} role="alert">
          {error}
        </Banner>
      ) : null}
    </div>
  );
}
