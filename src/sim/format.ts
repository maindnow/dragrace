/** Swiss formatting: CHF 12'500 */
export function formatChf(value: number): string {
  const n = Number.isFinite(value) ? Math.round(value) : 0;
  const digits = String(Math.abs(n)).replace(/\B(?=(\d{3})+(?!\d))/g, "'");
  return `CHF ${n < 0 ? '-' : ''}${digits}`;
}
