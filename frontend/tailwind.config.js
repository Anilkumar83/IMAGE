/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"IBM Plex Sans"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      colors: {
        ink: {
          950: '#0a0a0b',
          800: '#27272a',
          600: '#52525b',
          400: '#a1a1aa',
        },
        accent: {
          DEFAULT: '#1d4ed8',
          hover: '#1e40af',
          subtle: '#eff6ff',
        },
      },
    },
  },
  plugins: [],
};
