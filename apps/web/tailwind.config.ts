import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          navy: "#10283D",
          blue: "#176B87",
          teal: "#66D9C2",
          bg: "#F2F5F8",
        },
      },
    },
  },
  plugins: [],
};

export default config;
