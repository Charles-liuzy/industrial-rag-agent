/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "#F5F5F7",
        foreground: "#1D1D1F",
        muted: "#86868B",
        accent: "#007AFF",
        card: "#FFFFFF",
        border: "rgba(0,0,0,0.06)",
        dark: {
          background: "#000000",
          card: "#1C1C1E",
          foreground: "#F5F5F7",
          muted: "#98989D",
        },
      },
      fontFamily: {
        sans: [
          "-apple-system", "BlinkMacSystemFont", "SF Pro SC", "SF Pro Text",
          "PingFang SC", "Helvetica Neue", "Microsoft YaHei", "sans-serif",
        ],
      },
      borderRadius: {
        "apple": "18px",
      },
      boxShadow: {
        soft: "0 2px 16px rgba(0,0,0,0.06)",
        lift: "0 8px 32px rgba(0,0,0,0.10)",
      },
    },
  },
  plugins: [],
};
