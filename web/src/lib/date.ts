function toIso(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

/** Chúa nhật sắp tới (tính cả hôm nay). */
export function nextSunday(from = new Date()): string {
  const date = new Date(from)
  date.setDate(date.getDate() + ((7 - date.getDay()) % 7))
  return toIso(date)
}

/** `2026-11-29` -> `29.11.2026` */
export function displayDate(iso: string): string {
  const [year, month, day] = iso.slice(0, 10).split('-').map(Number)
  return `${day}.${month}.${year}`
}

export function defaultFileName(iso: string): string {
  return `Thờ Phượng_${displayDate(iso)}.pptx`
}
