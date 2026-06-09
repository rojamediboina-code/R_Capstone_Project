import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './app/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './hooks/**/*.{js,ts,jsx,tsx,mdx}'
  ],
  theme: {
    extend: {
      colors: {
        ink: '#0E1A24',
        sand: '#F5F1E8',
        ember: '#D95D39',
        moss: '#4A7C59',
        sky: '#8CBED6'
      },
      boxShadow: {
        panel: '0 18px 40px -24px rgba(14, 26, 36, 0.55)'
      },
      keyframes: {
        riseIn: {
          '0%': { opacity: '0', transform: 'translateY(14px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' }
        }
      },
      animation: {
        riseIn: 'riseIn 450ms ease-out forwards'
      }
    }
  },
  plugins: []
};

export default config;