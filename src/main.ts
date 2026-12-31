import { Game } from './game';

/** last resort: without this a phone that cannot draw the game would sit on a black screen */
function fail(err: unknown): void {
  console.error(err);
  const box = document.createElement('div');
  box.setAttribute('role', 'alert');
  box.style.cssText = 'position:fixed;inset:0;z-index:99;display:flex;align-items:center;justify-content:center;padding:32px;background:#07090C;color:#DCEBFF;font:600 18px sans-serif;text-align:center';
  box.textContent = document.documentElement.lang === 'en'
    ? 'The game could not start. Please close and reopen the app.'
    : 'Das Spiel konnte nicht starten. Bitte die App schliessen und neu öffnen.';
  document.body.append(box);
}

try {
  const game = new Game(document.getElementById('gl') as HTMLCanvasElement, document.getElementById('ui')!);
  // read-only hook for the end-to-end tests and for adb/WebView debugging
  (window as unknown as { neon402: Game }).neon402 = game;
  game.start().catch(fail);
} catch (err) { fail(err); }
