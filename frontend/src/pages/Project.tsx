import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { listShots, type Shot } from '../api/shots'
import { getMediaStatus } from '../api/media'
import { ShotCard } from '../components/ShotCard'
import { StatusBadge } from '../components/StatusBadge'
import { usePolling } from '../hooks/usePolling'
import { useState } from 'react'

export default function ProjectPage() {
  const { id: mediaFileId } = useParams<{ id: string }>()

  // Poll processing status until done
  const { data: statusData } = usePolling({
    fetcher: () => getMediaStatus(mediaFileId!),
    isDone: (d) => d.status === 'processed' || d.status === 'failed',
    interval: 2000,
    enabled: !!mediaFileId,
  })

  const status = statusData?.status ?? 'loading'

  const { data: shotsData, refetch } = useQuery({
    queryKey: ['shots', mediaFileId],
    queryFn: () => listShots(mediaFileId!),
    enabled: status === 'processed',
    refetchInterval: status === 'processing' ? 3000 : false,
  })

  const [shots, setShots] = useState<Shot[]>([])

  // Sync query data into local state for optimistic updates
  if (shotsData && shotsData.items.length !== shots.length) {
    setShots(shotsData.items)
  }

  function handleShotUpdate(updated: Shot) {
    setShots((prev) => prev.map((s) => (s.id === updated.id ? updated : s)))
  }

  return (
    <div className="min-h-screen p-8 max-w-7xl mx-auto">
      <header className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Media Library</h1>
          <p className="text-xs text-white/40 mt-0.5 font-mono">{mediaFileId}</p>
        </div>
        <StatusBadge status={status} />
      </header>

      {statusData?.error_msg && (
        <div className="mb-6 rounded-lg bg-red-500/10 border border-red-500/30 p-4 text-sm text-red-300">
          <strong>Processing failed:</strong> {statusData.error_msg}
        </div>
      )}

      {status === 'processing' || status === 'pending' ? (
        <div className="flex flex-col items-center justify-center py-24 text-white/40">
          <div className="w-10 h-10 rounded-full border-2 border-accent border-t-transparent animate-spin mb-4" />
          <p className="text-sm">Processing media…</p>
          <p className="text-xs mt-1">Detecting shots and extracting thumbnails</p>
        </div>
      ) : status === 'processed' && shots.length === 0 ? (
        <p className="text-sm text-white/40 py-24 text-center">No shots detected.</p>
      ) : (
        <div>
          <p className="text-sm text-white/40 mb-4">
            {shots.length} shot{shots.length !== 1 ? 's' : ''} detected
          </p>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
            {shots.map((shot) => (
              <ShotCard key={shot.id} shot={shot} onUpdate={handleShotUpdate} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
