/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        cg: {
          bg: "#F3F6FA",
          surface: "#FFFFFF",
          navy: "#152B46",
          "navy-secondary": "#243B58",
          cobalt: "#315CF5",
          aqua: "#20B8C9",
          slate: "#64748B",
          border: "#E1E7EF",
          critical: "#DC455B",
          warning: "#F0A943",
          success: "#159B79",
        },
      },
      fontFamily: {
        display: ["Plus Jakarta Sans", "Inter", "system-ui", "sans-serif"],
        sans: ["Inter", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      boxShadow: {
        "enterprise-sm": "0 1px 2px rgba(21, 43, 70, 0.05)",
        "enterprise-md": "0 10px 28px -12px rgba(21, 43, 70, 0.14), 0 1px 3px rgba(21, 43, 70, 0.05)",
        "enterprise-lg": "0 22px 48px -18px rgba(21, 43, 70, 0.18), 0 2px 6px rgba(21, 43, 70, 0.04)",
      },
    },
  },
  plugins: [],
};
