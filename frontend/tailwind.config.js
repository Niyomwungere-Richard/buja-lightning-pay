/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        buja: {
          green:  { DEFAULT: '#1B5E20', light: '#2E7D32', lighter: '#43A047', pale: '#E8F5E9' },
          red:    { DEFAULT: '#C62828', light: '#E53935', pale: '#FFEBEE' },
          gold:   { DEFAULT: '#F9A825', light: '#FDD835', pale: '#FFFDE7' },
          dark:   '#1A1A2E',
          gray:   '#6B7280',
        },
      },
      fontFamily: {
        sans: ['Noto Sans', 'system-ui', 'sans-serif'],
        heading: ['Outfit', 'system-ui', 'sans-serif'],
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-in-out',
        'slide-up': 'slideUp 0.4s ease-out',
        'pulse-green': 'pulseGreen 2s infinite',
        'bounce-slow': 'bounce 2s infinite',
      },
      keyframes: {
        fadeIn: { from: { opacity: 0 }, to: { opacity: 1 } },
        slideUp: { from: { transform: 'translateY(20px)', opacity: 0 }, to: { transform: 'translateY(0)', opacity: 1 } },
        pulseGreen: { '0%,100%': { boxShadow: '0 0 0 0 rgba(27,94,32,0.4)' }, '50%': { boxShadow: '0 0 0 10px rgba(27,94,32,0)' } },
      },
      borderRadius: { '2xl': '1rem', '3xl': '1.5rem' },
    },
  },
  plugins: [],
}
