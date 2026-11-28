import { describe, expect, it } from 'vitest'
import { base64ToBlob } from './file'

describe('base64ToBlob', () => {
  it('giữ nguyên từng byte', async () => {
    const blob = base64ToBlob(btoa('PK\u0003\u0004ÿ'), 'application/zip')
    expect(blob.type).toBe('application/zip')
    expect([...new Uint8Array(await blob.arrayBuffer())]).toEqual([80, 75, 3, 4, 255])
  })
})
