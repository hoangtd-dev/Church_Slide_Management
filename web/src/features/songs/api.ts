import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { queryKeys } from '../../lib/queries'
import type { SongInput } from '../../lib/types'

export function useSongMutations() {
  const client = useQueryClient()
  const refresh = () => client.invalidateQueries({ queryKey: queryKeys.songs })

  const save = useMutation({
    mutationFn: ({ id, ...values }: SongInput & { id?: string }) =>
      id ? api.songs.update(id, values) : api.songs.create(values),
    onSuccess: refresh,
  })
  const importMany = useMutation({ mutationFn: api.songs.importMany, onSuccess: refresh })
  const remove = useMutation({ mutationFn: api.songs.remove, onSuccess: refresh })

  return { save, importMany, remove }
}
