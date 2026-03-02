import { client } from './client'

export interface Shot {
  id: string
  media_file_id: string
  start_time: number
  end_time: number
  thumbnail_path: string | null
  scene_description: string | null
  created_at: string
}

export interface PaginatedShots {
  items: Shot[]
  total: number
  page: number
  page_size: number
}

export function listShots(mediaFileId: string, page = 1, pageSize = 50): Promise<PaginatedShots> {
  return client.get<PaginatedShots>(
    `/api/shots?media_file_id=${mediaFileId}&page=${page}&page_size=${pageSize}`,
  )
}

export function getShot(shotId: string): Promise<Shot> {
  return client.get<Shot>(`/api/shots/${shotId}`)
}

export function updateShot(shotId: string, data: { scene_description?: string }): Promise<Shot> {
  return client.patch<Shot>(`/api/shots/${shotId}`, data)
}
