export interface MediaUploadResponse {
  media_file_id: string
  status: string
}

export interface MediaStatusResponse {
  media_file_id: string
  status: 'pending' | 'processing' | 'processed' | 'failed'
  error_msg: string | null
}

export async function uploadMedia(
  file: File,
  fileType: 'narration' | 'footage' | 'image' | 'audio',
): Promise<MediaUploadResponse> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`/api/media/upload?file_type=${fileType}`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail ?? `Upload failed: HTTP ${response.status}`)
  }

  return response.json()
}

export async function getMediaStatus(mediaFileId: string): Promise<MediaStatusResponse> {
  const response = await fetch(`/api/media/${mediaFileId}/status`)
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.json()
}
