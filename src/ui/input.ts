import type { DriverInput } from '../core/types';
import { clamp } from './dom';

/** collects touch + keyboard state; the game loop reads it once per sim step */
export class RaceInput {
  /** analog pedal position, null while the pedal is not touched */
  pedal: number | null = null;
  keyGas = false;
  nitroTouch = false;
  nitroKey = false;
  /** once launched the throttle defaults to flat out; the pedal is only used to lift */
  private isLaunched = false;
  /** pedal height that counts as flat out after the launch */
  private ref = 1;
  private up = false;
  private down = false;
  private go = false;

  shiftUp(): void { this.up = true; }
  shiftDown(): void { this.down = true; }
  launch(): void { this.go = true; }

  get launched(): boolean { return this.isLaunched; }
  set launched(v: boolean) {
    // the thumb that held the revs on the line must not stay at part throttle
    if (v && !this.isLaunched) this.ref = Math.max(0.15, this.pedal ?? 1);
    this.isLaunched = v;
  }

  release(): void { this.pedal = null; this.ref = 1; }

  /** the throttle that applies right now */
  get throttle(): number {
    if (this.keyGas) return 1;
    if (!this.isLaunched) return clamp(this.pedal ?? 0);
    if (this.pedal === null || this.pedal >= this.ref - 0.08) return 1;
    return clamp(this.pedal / this.ref);
  }

  read(): DriverInput {
    const out: DriverInput = { throttle: this.throttle, shiftUp: this.up, shiftDown: this.down, nitro: this.nitroTouch || this.nitroKey, launch: this.go };
    this.up = this.down = this.go = false;
    return out;
  }

  /** back on the line: a thumb that still rests on the pedal keeps its position */
  restage(): void {
    this.ref = 1;
    this.isLaunched = this.up = this.down = this.go = false;
  }

  reset(): void {
    this.pedal = null;
    this.ref = 1;
    this.keyGas = this.nitroTouch = this.nitroKey = this.isLaunched = false;
    this.up = this.down = this.go = false;
  }
}
