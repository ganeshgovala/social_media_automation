/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: "#2563eb",
          dark: "#1d4ed8",
          ink: "#0f172a",
          paper: "#f1f5f9",
          muted: "#64748b",
        },
      },
    },
  },
  plugins: [],
};
