// Studio design tokens. Shots import colors from here — no hex literals in shot code.
// Adding a token? Record why in projects/<project>/DECISIONS.md.

export const TOKENS = Object.freeze({
  color: Object.freeze({
    bg: '#07070c',      // background, near-black with a violet cast
    main: '#7c5cff',    // primary violet
    magenta: '#ff4fd8', // accent 1
    cyan: '#40c8ff',    // accent 2
    title: '#f4f2ff',   // titles and UI text
  }),
  font: Object.freeze({
    // System stack only: shots must not load external fonts.
    display: '"Helvetica Neue", "Avenir Next", Arial, sans-serif',
  }),
  // Title-safe area as a fraction of frame size, per side.
  safeArea: 0.05,
});
