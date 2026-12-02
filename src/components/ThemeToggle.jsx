import { useEffect, useState } from "react";

export const themes = [
  { id: "previous", label: "Expensio original", colors: ["#9929ea", "#cc66da", "#faeb92"] },
  { id: "ocean-terracotta", label: "Ocean, terracotta & cream", colors: ["#1e5562", "#cf4c42", "#e7dbcd"] }
];

export function readThemePreference(value) {
  let storedValue = value;
  if (storedValue === undefined) {
    try {
      storedValue = localStorage.getItem("expenseTrackerTheme");
    } catch {
      storedValue = "";
    }
  }
  const [storedPalette, storedMode] = String(storedValue || "").split(":");
  if (storedPalette === "dark" || storedPalette === "light") {
    return { palette: "previous", mode: storedPalette };
  }
  const palette = themes.some((theme) => theme.id === storedPalette) ? storedPalette : "previous";
  const mode = storedMode === "dark" ? "dark" : "light";
  return { palette, mode };
}

export function applyThemePreference(preference) {
  document.documentElement.dataset.palette = preference.palette;
  document.documentElement.dataset.theme = preference.mode;
}

export function HeaderThemeToggle() {
  const [preference, setPreference] = useState(() => readThemePreference());

  useEffect(() => {
    const sync = () => setPreference(readThemePreference());
    window.addEventListener("theme-preference-change", sync);
    return () => window.removeEventListener("theme-preference-change", sync);
  }, []);

  const toggleMode = () => {
    const next = { ...readThemePreference(), mode: preference.mode === "dark" ? "light" : "dark" };
    applyThemePreference(next);
    try {
      localStorage.setItem("expenseTrackerTheme", `${next.palette}:${next.mode}`);
    } catch (error) {
      console.warn("Could not save the theme preference.", error);
    }
    setPreference(next);
    window.dispatchEvent(new Event("theme-preference-change"));
  };

  return <button className="theme-toggle header-theme-toggle" type="button" onClick={toggleMode}
    aria-label={`Switch to ${preference.mode === "dark" ? "light" : "dark"} theme`}>
    {preference.mode === "dark" ? "☀ Light" : "☾ Dark"}
  </button>;
}

export default function ThemeToggle() {
  const [preference, setPreference] = useState(() => readThemePreference());

  useEffect(() => {
    applyThemePreference(preference);
    try {
      localStorage.setItem("expenseTrackerTheme", `${preference.palette}:${preference.mode}`);
    } catch (error) {
      console.warn("Could not save the theme preference.", error);
    }
    window.dispatchEvent(new Event("theme-preference-change"));
  }, [preference]);

  const chooseMode = (mode) => setPreference((current) => ({ ...current, mode }));
  const choosePalette = (palette) => setPreference((current) => ({ ...current, palette }));

  return (
    <section className="theme-settings" aria-labelledby="theme-settings-title">
      <div>
        <span className="eyebrow">PERSONALIZE</span>
        <h2 id="theme-settings-title">Appearance</h2>
        <p className="card-note">Choose a color palette and light or dark mode.</p>
      </div>
      <fieldset className="theme-mode-options">
        <legend>Display mode</legend>
        {["light", "dark"].map((mode) => (
          <label className={`theme-mode-option${preference.mode === mode ? " selected" : ""}`} key={mode}>
            <input
              type="radio"
              name="theme-mode"
              value={mode}
              checked={preference.mode === mode}
              onChange={() => chooseMode(mode)}
            />
            <span>{mode === "light" ? "☀ Light" : "☾ Dark"}</span>
          </label>
        ))}
      </fieldset>
      <fieldset className="theme-palette-options">
        <legend>Color palette</legend>
        {themes.map((theme) => (
          <label className={`theme-palette-option${preference.palette === theme.id ? " selected" : ""}`} key={theme.id}>
            <input
              type="radio"
              name="theme-palette"
              value={theme.id}
              checked={preference.palette === theme.id}
              onChange={() => choosePalette(theme.id)}
            />
            <span className="theme-palette-colors" aria-hidden="true">
              {theme.colors.map((color) => <i key={color} style={{ backgroundColor: color }} />)}
            </span>
            <span>{theme.label}</span>
          </label>
        ))}
      </fieldset>
    </section>
  );
}
