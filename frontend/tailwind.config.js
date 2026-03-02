/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: '#1a1a2e',
          elevated: '#16213e',
          card: '#0f3460',
        },
        accent: {
          DEFAULT: '#e94560',
          hover: '#c73652',
        },
      },
    },
  },
  plugins: [],
}
