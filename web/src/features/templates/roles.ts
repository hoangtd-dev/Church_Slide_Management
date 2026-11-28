import type { SlideRole } from '../../lib/types'

export const ROLE_NAMES: Record<SlideRole, string> = {
  cover: 'Bìa',
  song_title: 'Tiêu đề bài hát',
  song_lyrics: 'Lời bài hát',
  dd_title: 'Tiêu đề đối đáp',
  dd_verse: 'Câu đối đáp',
  sermon_title: 'Tiêu đề bài giảng',
  sermon_verse: 'Câu bài giảng',
}

export const ROLE_HINTS: Record<SlideRole, string> = {
  cover: 'Slide đầu tiên của file.',
  song_title: 'Slide ghi “Song 1”.',
  song_lyrics: 'Slide mẫu cho lời bài hát.',
  dd_title: 'Slide ghi “KINH THÁNH ĐỐI ĐÁP”.',
  dd_verse: 'Slide mẫu cho từng câu đối đáp.',
  sermon_title: 'Slide ghi “BÀI GIẢNG”.',
  sermon_verse: 'Slide câu Kinh Thánh có khung địa chỉ ở nửa dưới.',
}
