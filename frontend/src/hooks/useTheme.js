import { useCallback, useEffect, useState } from "react";

const STORAGE_KEY = "theme";

// Mirrors the inline script in index.html that runs before React mounts --
// keep both in sync if this logic changes, otherwise the first paint can
// flash the wrong theme.
function getStoredTheme() {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored === "light" || stored === "dark") return stored;
  } catch {
    // localStorage can throw in private-browsing/blocked-storage contexts;
    // fall through to the OS preference.
  }
  return null;
}

function prefersDark() {
  return window.matchMedia("(prefers-color-scheme: dark)").matches;
}

function applyTheme(explicitTheme, resolvedTheme) {
  const root = document.documentElement;
  // [data-theme] drives the CSS-variable overrides (:root[data-theme="dark"]
  // in index.css) and must stay unset when following the OS, so the
  // prefers-color-scheme media query keeps working without JS.
  if (explicitTheme) {
    root.setAttribute("data-theme", explicitTheme);
  } else {
    root.removeAttribute("data-theme");
  }
  // [data-resolved-theme] is always a concrete value (never unset), so the
  // Tailwind `dark:` custom variant has something to match even when the
  // person hasn't made an explicit choice -- used for fixed palettes (e.g.
  // subject colors) that can't just swap a CSS variable.
  root.setAttribute("data-resolved-theme", resolvedTheme);
}

// `theme` is null when following the OS preference (no explicit override
// stored yet); otherwise it's the person's explicit choice. `isDark` is
// always a concrete resolved value.
export default function useTheme() {
  const [theme, setThemeState] = useState(() => getStoredTheme());
  const [isDark, setIsDark] = useState(() => {
    const stored = getStoredTheme();
    return stored ? stored === "dark" : prefersDark();
  });

  useEffect(() => {
    applyTheme(theme, isDark ? "dark" : "light");
  }, [theme, isDark]);

  // Tracks OS-level changes live while no explicit choice is stored, so
  // e.g. the system switching to dark at sunset updates the app without a
  // reload.
  useEffect(() => {
    if (theme) return;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const handleChange = (event) => setIsDark(event.matches);
    media.addEventListener("change", handleChange);
    return () => media.removeEventListener("change", handleChange);
  }, [theme]);

  // Keep multiple hook instances (toggle in sidebar + elsewhere) in sync.
  useEffect(() => {
    const onSync = () => {
      const stored = getStoredTheme();
      setThemeState(stored);
      setIsDark(stored ? stored === "dark" : prefersDark());
    };
    window.addEventListener("studymate-theme", onSync);
    return () => window.removeEventListener("studymate-theme", onSync);
  }, []);

  const setTheme = useCallback((next) => {
    setThemeState(next);
    setIsDark(next ? next === "dark" : prefersDark());
    try {
      if (next) {
        localStorage.setItem(STORAGE_KEY, next);
      } else {
        localStorage.removeItem(STORAGE_KEY);
      }
    } catch {
      // Best-effort persistence -- the toggle still works for this session
      // even if storage is unavailable.
    }
    window.dispatchEvent(new Event("studymate-theme"));
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme(isDark ? "light" : "dark");
  }, [isDark, setTheme]);

  // theme: null (follow system) | "light" | "dark"; setTheme(null|"light"|"dark").
  return { theme, isDark, toggleTheme, setTheme };
}
