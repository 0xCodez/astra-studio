// Studio design tokens. Shots import colors from here — no hex literals in shot code.
// Adding a token? Record why in projects/<project>/DECISIONS.md.

export const TOKENS = Object.freeze({
  color: Object.freeze({
    bg: '#07070c',      // background, near-black with a violet cast
    main: '#7c5cff',    // primary violet
    magenta: '#ff4fd8', // accent 1
    cyan: '#40c8ff',    // accent 2
    title: '#f4f2ff',   // titles and UI text
    // Great Hall · D-07
    candle: '#ffb45e',
    ember: '#ff6a1f',
    gold: '#d9a441',
    night: '#0b1630',
    moon: '#9fc2ff',
    stone: '#6b5a4c',
    pine: '#1f3d2a',
    linen: '#e9dcc3',
  }),
  // Breakdown passes (?pass=clay|wire): neutral grays, never used in a final frame.
  pass: Object.freeze({
    clay: '#9b9ba1',       // matte clay surface
    background: '#26262c', // backdrop behind clay, replaces sky and scene background
    wire: '#16161b',       // wireframe lines over clay
    lightSky: '#ffffff',   // fallback lights, only for shots that have no lights
    lightGround: '#3a3a40',
  }),
  font: Object.freeze({
    // System stack only: shots must not load external fonts.
    display: '"Helvetica Neue", "Avenir Next", Arial, sans-serif',
    serif: '"Georgia", "Times New Roman", serif', // Great Hall · D-08
  }),
  // Title-safe area as a fraction of frame size, per side.
  safeArea: 0.05,
});
