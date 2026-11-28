import { useCallback, useEffect, useState } from 'react'
import { defaultFileName } from '../../lib/date'
import { newDraft, upgradeDraft, type Draft } from './draft'

// Chỉ là lựa chọn đang làm dở, nằm trong trình duyệt (không lưu lên máy chủ).
const STORAGE_KEY = 'church-slide:draft:v1'

function loadDraft(): Draft {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) return upgradeDraft(JSON.parse(stored))
  } catch {
    // Bản nháp hỏng: bắt đầu lại.
  }
  return newDraft()
}

export type UpdateDraft = (patch: Partial<Draft> | ((draft: Draft) => Partial<Draft>)) => void

export function useDraft() {
  const [draft, setDraft] = useState<Draft>(loadDraft)
  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(draft))
  }, [draft])

  const update = useCallback<UpdateDraft>((patch) => {
    setDraft((current) => {
      const next = { ...current, ...(typeof patch === 'function' ? patch(current) : patch) }
      if (!next.customFileName) next.file_name = defaultFileName(next.service_date)
      return next
    })
  }, [])

  const reset = useCallback(() => setDraft(newDraft()), [])
  const restore = useCallback((previous: Draft) => setDraft(previous), [])
  return { draft, update, reset, restore }
}
