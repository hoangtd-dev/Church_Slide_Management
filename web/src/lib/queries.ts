/** Truy vấn dùng chung. */
import { useQuery } from '@tanstack/react-query'
import { api } from './api'
import type { SongLibrary } from './types'

export const queryKeys = {
  songs: ['songs'] as const,
  template: ['template'] as const,
  chapter: (book: number, chapter: number) => ['chapter', book, chapter] as const,
}

const songLibrary = { queryKey: queryKeys.songs, queryFn: api.songs.list }
const selectSongs = (library: SongLibrary) => library.songs
const selectStorage = (library: SongLibrary) => library.storage

export function useSongs() {
  return useQuery({ ...songLibrary, select: selectSongs })
}

export function useSongStorage() {
  return useQuery({ ...songLibrary, select: selectStorage }).data
}

export function useTemplate() {
  return useQuery({ queryKey: queryKeys.template, queryFn: api.template.get })
}

export function useBooks() {
  return useQuery({ queryKey: ['books'], queryFn: api.bible.books, staleTime: Infinity })
}
