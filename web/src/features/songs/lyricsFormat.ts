/** Chuyển bản lời đã làm sạch sang văn bản sửa tay và ngược lại. */
import type { Section, SectionType } from '../../lib/types'

const HEADER = /^##\s*(V|DK|BR)(?:\s+x(\d))?\s*$/i

export function sectionsToText(sections: Section[]): string {
  return sections
    .map((s) =>
      [`## ${s.type}${s.repeat > 1 ? ` x${s.repeat}` : ''}`, ...s.lines].join('\n'),
    )
    .join('\n\n')
}

export function textToSections(text: string): Section[] {
  const sections: Section[] = []
  for (const raw of text.split('\n')) {
    const line = raw.trim()
    if (!line) continue
    const header = HEADER.exec(line)
    if (header) {
      sections.push({
        type: header[1].toUpperCase() as SectionType,
        repeat: Number(header[2] ?? 1) || 1,
        lines: [],
      })
      continue
    }
    if (!sections.length) sections.push({ type: 'V', repeat: 1, lines: [] })
    sections[sections.length - 1].lines.push(line)
  }
  return sections.filter((s) => s.lines.length)
}

/** Nhập hàng loạt: mỗi bài bắt đầu bằng dòng `=== Tên bài ===`. */
export function splitBulkImport(text: string): { title: string; raw_lyrics: string }[] {
  const parts = text.replace(/\r\n?/g, '\n').split(/^\s*===\s*(.+?)\s*===\s*$/m)
  const songs = []
  for (let i = 1; i < parts.length; i += 2) {
    songs.push({ title: parts[i].trim(), raw_lyrics: (parts[i + 1] ?? '').trim() })
  }
  return songs
}
