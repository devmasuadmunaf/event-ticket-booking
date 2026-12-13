/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        paper: '#EDF0F7',   // page background (also the colour of ticket "punch holes")
        ink: '#101A33',     // text
        muted: '#5B6784',
        line: '#D3D9E8',
        brand: { DEFAULT: '#2F3FE0', dark: '#2331B8', soft: '#E4E7FD' },
        ok: '#17835A',
        danger: '#C93C3C',
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'system-ui', 'sans-serif'],
        sans: ['Figtree', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
