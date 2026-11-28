export const PPTX_TYPE =
  'application/vnd.openxmlformats-officedocument.presentationml.presentation'

export function base64ToBlob(base64: string, type: string): Blob {
  const binary = atob(base64)
  const bytes = Uint8Array.from(binary, (char) => char.charCodeAt(0))
  return new Blob([bytes], { type })
}
