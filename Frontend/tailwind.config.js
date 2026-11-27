/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        plum: {
          DEFAULT: '#4A1050',
          700: '#3B0C40',
          900: '#2A0830',
        },
        maroon: {
          DEFAULT: '#7B2A5C',
          600: '#6A2350',
        },
        pink: {
          DEFAULT: '#E5237F',
        },
        lavender: {
          DEFAULT: '#C9B6E4',
          light: '#EDE6F6',
        },
        mist: '#F8F5FA',
        muted: '#6B5470',
      },
      fontFamily: {
        sans: ['Outfit', 'system-ui', 'sans-serif'],
      },
      maxWidth: {
        site: '80rem',
      },
    },
  },
  plugins: [],
}
