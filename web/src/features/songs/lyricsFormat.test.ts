import { describe, expect, it } from 'vitest'
import { formatRanges, searchKey } from '../../lib/text'
import { sectionsToText, splitBulkImport, textToSections } from './lyricsFormat'

describe('lyrics format', () => {
  it('round-trips cleaned sections', () => {
    const sections = [
      { type: 'V' as const, repeat: 1, lines: ['a', 'b'] },
      { type: 'DK' as const, repeat: 2, lines: ['c'] },
    ]
    expect(textToSections(sectionsToText(sections))).toEqual(sections)
  })

  it('splits bulk import by title lines', () => {
    expect(splitBulkImport('=== Một ===\nlời 1\n\n=== Hai ===\n')).toEqual([
      { title: 'Một', raw_lyrics: 'lời 1' },
      { title: 'Hai', raw_lyrics: '' },
    ])
  })
})

describe('text helpers', () => {
  it('matches without diacritics', () => {
    expect(searchKey('Đấng Chí Cao – Giê-xu')).toBe('dangchicaogiexu')
  })

  it('formats verse ranges', () => {
    expect(formatRanges([6, 1, 3, 5])).toBe('1,3,5-6')
  })
})
