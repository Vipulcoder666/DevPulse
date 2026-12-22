/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        canvas: '#0b0f14',
        surface: '#11161d',
        elevated: '#161d26',
        borderSubtle: '#222b36',
        borderHover: '#2f3b4a',
        ink: '#e6edf3',
        inkMuted: '#8b949e',
        accent: '#10b981',
        accentSoft: '#064e3b',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
    },
  },
  plugins: [],
};
