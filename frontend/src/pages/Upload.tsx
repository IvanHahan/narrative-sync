import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadMedia } from '../api/media'
import { UploadZone } from '../components/UploadZone'
import { StatusBadge } from '../components/StatusBadge'

type FileEntry = {
  file: File
  type: 'narration' | 'footage'
  mediaFileId?: string
  status: 'idle' | 'uploading' | 'pending' | 'error'
  error?: string
}

export default function UploadPage() {
  const navigate = useNavigate()
  const [entries, setEntries] = useState<FileEntry[]>([])

  function addFile(file: File, type: 'narration' | 'footage') {
    setEntries((prev) => [...prev, { file, type, status: 'idle' }])
  }

  async function startUpload(entry: FileEntry, index: number) {
    setEntries((prev) =>
      prev.map((e, i) => (i === index ? { ...e, status: 'uploading' } : e)),
    )
    try {
      const result = await uploadMedia(entry.file, entry.type)
      setEntries((prev) =>
        prev.map((e, i) =>
          i === index ? { ...e, mediaFileId: result.media_file_id, status: 'pending' } : e,
        ),
      )
    } catch (err) {
      setEntries((prev) =>
        prev.map((e, i) =>
          i === index ? { ...e, status: 'error', error: String(err) } : e,
        ),
      )
    }
  }

  async function uploadAll() {
    for (let i = 0; i < entries.length; i++) {
      if (entries[i].status === 'idle') await startUpload(entries[i], i)
    }
  }

  const uploadedIds = entries.filter((e) => e.mediaFileId).map((e) => e.mediaFileId!)

  return (
    <div className="min-h-screen p-8 max-w-4xl mx-auto">
      <header className="mb-10">
        <h1 className="text-3xl font-bold tracking-tight">narrative-sync</h1>
        <p className="mt-1 text-white/50 text-sm">
          Semantic video composition — upload narration + footage to get started
        </p>
      </header>

      <div className="grid grid-cols-2 gap-6 mb-8">
        <UploadZone
          label="Narration Video"
          onFile={(file) => addFile(file, 'narration')}
        />
        <UploadZone
          label="Source Footage"
          onFile={(file) => addFile(file, 'footage')}
        />
      </div>

      {entries.length > 0 && (
        <div className="space-y-3 mb-8">
          <h2 className="text-sm font-semibold text-white/70 uppercase tracking-wider">Queue</h2>
          {entries.map((entry, i) => (
            <div
              key={i}
              className="flex items-center justify-between bg-surface-elevated rounded-lg px-4 py-3"
            >
              <div>
                <p className="text-sm font-medium truncate max-w-xs">{entry.file.name}</p>
                <p className="text-xs text-white/40 capitalize">{entry.type}</p>
              </div>
              <StatusBadge status={entry.status === 'idle' ? 'pending' : entry.status} />
              {entry.error && (
                <p className="text-xs text-red-400 ml-3 truncate max-w-xs">{entry.error}</p>
              )}
            </div>
          ))}
        </div>
      )}

      <div className="flex gap-4">
        {entries.length > 0 && (
          <button
            onClick={uploadAll}
            className="bg-accent hover:bg-accent-hover text-white text-sm font-medium rounded-lg px-6 py-2.5 transition-colors"
          >
            Upload All
          </button>
        )}
        {uploadedIds.length > 0 && (
          <button
            onClick={() => navigate(`/projects/${uploadedIds[0]}`)}
            className="bg-white/10 hover:bg-white/20 text-white text-sm font-medium rounded-lg px-6 py-2.5 transition-colors"
          >
            Open Library →
          </button>
        )}
      </div>
    </div>
  )
}
