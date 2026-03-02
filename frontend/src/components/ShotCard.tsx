import { useState } from 'react'
import type { Shot } from '../api/shots'
import { updateShot } from '../api/shots'

interface ShotCardProps {
  shot: Shot
  onUpdate?: (updated: Shot) => void
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = (seconds % 60).toFixed(1).padStart(4, '0')
  return `${m}:${s}`
}

export function ShotCard({ shot, onUpdate }: ShotCardProps) {
  const [editing, setEditing] = useState(false)
  const [description, setDescription] = useState(shot.scene_description ?? '')
  const [saving, setSaving] = useState(false)

  const thumbnailUrl = shot.thumbnail_path
    ? `/${shot.thumbnail_path.replace(/^.*?uploads\//, 'uploads/')}`
    : null

  async function handleSave() {
    setSaving(true)
    try {
      const updated = await updateShot(shot.id, { scene_description: description })
      onUpdate?.(updated)
      setEditing(false)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="rounded-lg overflow-hidden bg-surface-elevated border border-white/10 hover:border-white/20 transition-colors">
      {/* Thumbnail */}
      <div className="aspect-video bg-surface-card flex items-center justify-center">
        {thumbnailUrl ? (
          <img src={thumbnailUrl} alt={`Shot ${shot.id}`} className="w-full h-full object-cover" />
        ) : (
          <span className="text-xs text-white/40">No thumbnail</span>
        )}
      </div>

      {/* Metadata */}
      <div className="p-3 space-y-2">
        <div className="flex items-center justify-between text-xs text-white/60">
          <span>{formatTime(shot.start_time)}</span>
          <span>→</span>
          <span>{formatTime(shot.end_time)}</span>
          <span className="text-white/40">{(shot.end_time - shot.start_time).toFixed(1)}s</span>
        </div>

        {editing ? (
          <div className="space-y-1">
            <textarea
              className="w-full bg-surface text-sm text-white rounded border border-white/20 p-2 resize-none focus:outline-none focus:border-accent"
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Scene description…"
            />
            <div className="flex gap-2">
              <button
                onClick={handleSave}
                disabled={saving}
                className="text-xs bg-accent hover:bg-accent-hover disabled:opacity-50 rounded px-2 py-1 transition-colors"
              >
                {saving ? 'Saving…' : 'Save'}
              </button>
              <button
                onClick={() => setEditing(false)}
                className="text-xs text-white/60 hover:text-white px-2 py-1"
              >
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <button
            onClick={() => setEditing(true)}
            className="text-xs text-white/50 hover:text-white/80 text-left w-full"
          >
            {shot.scene_description || '+ Add description'}
          </button>
        )}
      </div>
    </div>
  )
}
