import { useCallback, useState } from 'react'
import { clsx } from 'clsx'

interface UploadZoneProps {
  label: string
  accept?: string
  onFile: (file: File) => void
  disabled?: boolean
}

export function UploadZone({ label, accept = 'video/*', onFile, disabled = false }: UploadZoneProps) {
  const [dragging, setDragging] = useState(false)

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      setDragging(false)
      if (disabled) return
      const file = e.dataTransfer.files[0]
      if (file) onFile(file)
    },
    [disabled, onFile],
  )

  return (
    <label
      className={clsx(
        'flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 cursor-pointer transition-colors',
        dragging ? 'border-accent bg-accent/10' : 'border-white/20 hover:border-white/40',
        disabled && 'opacity-50 pointer-events-none',
      )}
      onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
    >
      <input
        type="file"
        className="sr-only"
        accept={accept}
        disabled={disabled}
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) onFile(file)
        }}
      />
      <div className="text-4xl mb-3">🎬</div>
      <p className="text-sm font-medium text-white">{label}</p>
      <p className="text-xs text-white/40 mt-1">Drag & drop or click to browse</p>
    </label>
  )
}
