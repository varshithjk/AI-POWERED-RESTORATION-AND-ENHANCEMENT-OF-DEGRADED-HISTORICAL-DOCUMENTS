/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        parchment: {
          50: '#fdf8f0',
          100: '#f9edd8',
          200: '#f2d9b0',
          300: '#e8c07f',
          400: '#dba04e',
          500: '#cc8530',
          600: '#b56a22',
          700: '#96521d',
          800: '#7a431e',
          900: '#643a1c',
        },
        ink: {
          50: '#f5f5f0',
          100: '#e8e8df',
          200: '#d0d0c0',
          300: '#afafaa',
          400: '#878780',
          500: '#6b6b63',
          600: '#565650',
          700: '#484841',
          800: '#3d3d38',
          900: '#282821',
          950: '#181812',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        serif: ['Crimson Text', 'Georgia', 'serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
    },
  },
  plugins: [],
}
