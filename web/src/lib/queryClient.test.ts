import { describe, expect, it } from 'vitest'
import { ApiError } from './api'
import { createQueryClient, currentUserKey } from './queryClient'

const failWith = async (status: number) => {
  const client = createQueryClient()
  client.setQueryData(currentUserKey, { username: 'admin' })
  await client
    .fetchQuery({
      queryKey: ['x'],
      queryFn: () => Promise.reject(new ApiError('lỗi', status, 'x', null)),
      retry: false,
    })
    .catch(() => undefined)
  return client.getQueryData(currentUserKey)
}

describe('createQueryClient', () => {
  it('đăng xuất khi API trả 401', async () => {
    expect(await failWith(401)).toBeNull()
  })

  it('giữ phiên với lỗi khác', async () => {
    expect(await failWith(500)).toEqual({ username: 'admin' })
  })
})
