/** Debug switches for the twelve client features. Set before View.init(); compiled into the shaders, so they cost nothing in the game. */
export const FEATURES = ['noise', 'normal', 'rough', 'ao', 'hdri', 'shadow', 'reflection', 'sss', 'particles', 'volumetric', 'motionblur', 'grade'] as const;
export type Feature = (typeof FEATURES)[number];
export const OFF = new Set<string>();
export const on = (f: Feature) => !OFF.has(f);
/** defines OFF_NOISE, OFF_NORMAL … for every material */
export function offDefines(): Record<string, number> { const d: Record<string, number> = {}; for (const f of OFF) d['OFF_' + f.toUpperCase()] = 1; return d; }
