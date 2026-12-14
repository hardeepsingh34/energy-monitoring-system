import { Sun, Moon } from "lucide-react";

import { useTheme } from "../../hooks/useTheme";

import "../../styles/theme.css";

export default function ThemeToggle() {
  const { isDark, toggleTheme } = useTheme();

  return (
    <button
      type="button"
      className={`theme-toggle ${
        isDark ? "dark-mode" : "light-mode"
      }`}
      onClick={toggleTheme}
      role="switch"
      aria-checked={isDark}
      aria-label="Dark mode"
      title={
        isDark
          ? "Switch to day mode"
          : "Switch to night mode"
      }
    >
      <span className="theme-toggle-slider" />

      <span className="theme-toggle-icon sun-icon">
        <Sun size={17} />
      </span>

      <span className="theme-toggle-icon moon-icon">
        <Moon size={17} />
      </span>
    </button>
  );
}