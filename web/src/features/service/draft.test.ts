import { describe, expect, it } from 'vitest'
import { draftBlockers, newDraft, newPassage, toConfig, upgradeDraft } from './draft'

const loaded = newPassage({ loaded: true, selected_verses: [16] })

describe('Phần 2 nhiều đoạn', () => {
  it('chỉ gửi những đoạn đã tải và có chọn câu, đúng thứ tự', () => {
    const draft = newDraft()
    const second = newPassage({ loaded: true, selected_verses: [1] })
    draft.part2.passages = [loaded, newPassage(), second]

    expect(toConfig(draft).part2?.passages.map((p) => p.id)).toEqual([loaded.id, second.id])
    expect(draftBlockers(draft)).toEqual(['Phần 2: 1 đoạn chưa bấm “Tải câu”.'])
  })

  it('không gửi Phần 2 khi chưa có gì', () => {
    expect(toConfig(newDraft()).part2).toBeNull()
  })

  it('bỏ qua đoạn Kinh Thánh khi đang dùng văn bản dán', () => {
    const draft = newDraft()
    draft.part2 = { ...draft.part2, mode: 'paste', pasted: 'Một dòng', passages: [newPassage()] }

    expect(toConfig(draft).part2?.passages).toEqual([])
    expect(draftBlockers(draft)).toEqual([])
  })
})

describe('upgradeDraft', () => {
  it('đổi bản nháp cũ (một đoạn) sang danh sách đoạn', () => {
    const old = { part2: { mode: 'bible', book_idx: 18, chapter: 91, verses: [1, 2] } }

    const [passage] = upgradeDraft(old).part2.passages

    expect(passage).toMatchObject({
      book_idx: 18,
      chapter: 91,
      v_from: 1,
      v_to: 2,
      selected_verses: [1, 2],
    })
    expect(passage.loaded).toBe(true)
  })

  it('giữ văn bản đã dán và bỏ tùy chọn đánh số cũ', () => {
    const old = { part2: { mode: 'paste', pasted: 'Câu', numbering: 'seq', excluded: [] } }

    expect(upgradeDraft(old).part2).toEqual({
      mode: 'paste',
      pasted: 'Câu',
      excluded: [],
      passages: [],
    })
  })

  it('chịu được bản nháp không có Phần 2', () => {
    expect(upgradeDraft({ part2: null }).part2.passages).toEqual([])
  })
})
