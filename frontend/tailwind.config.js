/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['Outfit', 'sans-serif'],
        sans: ['Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'Share Tech Mono', 'monospace'],
      },
      colors: {
        navy: {
          950: '#040812',
          900: '#060A14',
          800: '#0A1020',
          700: '#0D2560',
          600: '#1C4294',
        },
        santander: '#EC0000',
        bice: '#0066B3',
        accent: '#EF3800',
        cyanpulse: '#00D4FF',
      },
    },
  },
  plugins: [],
}
