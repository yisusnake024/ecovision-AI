/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/templates/**/*.html",
    "./app/static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        eco: {
          950: "#022c22",
          900: "#064e3b",
          800: "#065f46",
          700: "#047857",
          600: "#059669",
          500: "#10b981",
          400: "#34d399",
          300: "#6ee7b7",
          200: "#a7f3d0",
        },
        surface: "rgba(16,185,129,0.08)",
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 40px rgba(16, 185, 129, 0.25)",
        card: "0 8px 32px rgba(0, 0, 0, 0.35)",
      },
      backgroundImage: {
        "eco-gradient": "radial-gradient(ellipse at top, #064e3b 0%, #022c22 55%, #011a14 100%)",
      },
    },
  },
  plugins: [],
};
