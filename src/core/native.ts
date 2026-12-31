/**
 * Typed access to the Android shell (`window.NeonNative`) with web fallbacks.
 * Events sent by the shell on `window`: nativeback, nativepause, nativeresume, nativethermal {status}.
 * The shell also sets the CSS variables --safe-left/top/right/bottom (display cutout):
 *   padding-left: var(--safe-left, env(safe-area-inset-left));
 */
export type Haptic = 'light' | 'medium' | 'heavy';
/** 0 none, 1 light, 2 moderate, 3 severe, 4 critical, 5 emergency, 6 shutdown */
export type ThermalStatus = number;
export interface DeviceInfo {
  platform: 'android' | 'web';
  manufacturer?: string; model?: string; soc?: string; sdk?: number; appVersion?: string;
  webView?: string; refreshRate?: number; density: number; ramMb?: number; lowRam: boolean; lang: string;
  safeArea?: { left: number; top: number; right: number; bottom: number };
}

interface Bridge {
  vibrate(kind: Haptic | 'rumble' | 'stop', amplitude: number, durationMs: number): void;
  share(pngBase64: string, text: string): boolean;
  deviceInfo(): string;
  thermalStatus(): number;
  keepScreenOn(on: boolean): void;
  saveBackup(json: string): boolean;
  loadBackup(): string;
  exit(): void;
}

const bridge = (): Bridge | undefined => (globalThis as unknown as { NeonNative?: Bridge }).NeonNative;
const BACKUP_KEY = 'neon402.backup';
const WEB_PATTERNS: Record<Haptic, number> = { light: 10, medium: 22, heavy: 45 };
const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

let wakeLock: { release(): Promise<void> } | null = null;

function webVibrate(ms: number): void {
  try { globalThis.navigator?.vibrate?.(ms); } catch { /* not allowed before a user gesture */ }
}

function listen(type: string, fn: (e: Event) => void, target: EventTarget = window): () => void {
  target.addEventListener(type, fn);
  return () => target.removeEventListener(type, fn);
}

export const native = {
  get isApp(): boolean { return !!bridge(); },

  vibrate(kind: Haptic, amplitude = 1): void {
    const b = bridge();
    if (b) b.vibrate(kind, clamp01(amplitude), 0);
    else webVibrate(WEB_PATTERNS[kind]);
  },

  /** Engine rumble; call again before durationMs ends to keep it going. */
  rumble(amplitude: number, durationMs = 120): void {
    const b = bridge();
    if (b) b.vibrate('rumble', clamp01(amplitude), Math.round(durationMs));
    else if (amplitude > 0) webVibrate(Math.round(durationMs));
  },

  stopVibration(): void {
    const b = bridge();
    if (b) b.vibrate('stop', 0, 0);
    else webVibrate(0);
  },

  /** @param png data URL or plain base64 of a PNG ('' = text only) */
  async share(png: string, text: string): Promise<boolean> {
    const b = bridge();
    if (b) return b.share(png, text);
    try {
      if (!navigator.share) return false;
      const data: ShareData = { text };
      if (png) {
        const raw = atob(png.slice(png.indexOf(',') + 1));
        const file = new File([Uint8Array.from(raw, (c) => c.charCodeAt(0))], 'neon402.png', { type: 'image/png' });
        if (navigator.canShare?.({ files: [file] })) data.files = [file];
      }
      await navigator.share(data);
      return true;
    } catch {
      return false;
    }
  },

  deviceInfo(): DeviceInfo {
    const b = bridge();
    if (b) return JSON.parse(b.deviceInfo()) as DeviceInfo;
    const nav = globalThis.navigator as (Navigator & { deviceMemory?: number }) | undefined;
    const gb = nav?.deviceMemory;
    return {
      platform: 'web', density: globalThis.devicePixelRatio || 1,
      ramMb: gb ? gb * 1024 : undefined, lowRam: !!gb && gb <= 2, lang: (nav?.language ?? 'en').slice(0, 2),
    };
  },

  thermalStatus(): ThermalStatus { return bridge()?.thermalStatus() ?? 0; },

  /** Turn on for a race, off again in menus. */
  keepScreenOn(on: boolean): void {
    const b = bridge();
    if (b) { b.keepScreenOn(on); return; }
    const api = (globalThis.navigator as unknown as { wakeLock?: { request(t: 'screen'): Promise<{ release(): Promise<void> }> } })?.wakeLock;
    if (on && api) api.request('screen').then((l) => { wakeLock = l; }, () => {});
    else if (!on) { void wakeLock?.release(); wakeLock = null; }
  },

  /** Second copy of the save game, survives a cleared WebView storage. */
  saveBackup(json: string): boolean {
    const b = bridge();
    if (b) return b.saveBackup(json);
    try { localStorage.setItem(BACKUP_KEY, json); return true; } catch { return false; }
  },

  loadBackup(): string | null {
    const b = bridge();
    if (b) return b.loadBackup() || null;
    try { return localStorage.getItem(BACKUP_KEY); } catch { return null; }
  },

  /** Closes the app (no effect in a browser). */
  exit(): void { bridge()?.exit(); },

  /**
   * Android back button. Register exactly one handler: return true if it went back one screen,
   * false in the main menu, which closes the app.
   */
  onBack(handler: () => boolean): () => void {
    return listen('nativeback', () => { if (!handler()) native.exit(); });
  },

  onPause(fn: () => void): () => void {
    if (bridge()) return listen('nativepause', () => fn());
    return listen('visibilitychange', () => { if (document.hidden) fn(); }, document);
  },

  onResume(fn: () => void): () => void {
    if (bridge()) return listen('nativeresume', () => fn());
    return listen('visibilitychange', () => { if (!document.hidden) fn(); }, document);
  },

  /** Lower the quality at status >= 2 (moderate). */
  onThermal(fn: (status: ThermalStatus) => void): () => void {
    return listen('nativethermal', (e) => fn((e as CustomEvent<{ status: number }>).detail.status));
  },
};
