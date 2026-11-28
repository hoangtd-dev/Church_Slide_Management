import type { Song } from './types'

export const hasLyrics = (song: Song) => song.parsed.sections.some((s) => s.lines.length > 0)

/** Có lời nhưng người dùng chưa kiểm tra: vẫn tạo slide được, kèm cảnh báo. */
export const needsReview = (song: Song) => hasLyrics(song) && !song.approved
