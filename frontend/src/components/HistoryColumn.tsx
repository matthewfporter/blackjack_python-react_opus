import { useId, useState } from 'react'
import { useHistory } from '../hooks/useHistory'
import { usePlayer } from '../hooks/usePlayer'
import { HistoryPanel } from './HistoryPanel'

interface HistoryColumnProps {
  names: string[]
  refreshKey: number
  /** Narrow screens: whether the history overlay is showing. Wide screens always show it. */
  open: boolean
  onClose: () => void
}

/** One tab per seated player; only the column itself scrolls. */
export function HistoryColumn({ names, refreshKey, open, onClose }: HistoryColumnProps) {
  const [selected, setSelected] = useState(0)
  const baseId = useId()
  const index = Math.min(selected, names.length - 1)
  const name = names[index]
  const { player } = usePlayer(name, refreshKey)
  const history = useHistory(name, refreshKey)
  const displayName = player?.name ?? name

  return (
    <aside
      id="history-column"
      className={`history-column ${open ? 'history-column--open' : ''}`}
      aria-label="Score history"
    >
      <div className="history-column__top">
        <div role="tablist" aria-label="Player histories" className="history-tabs">
          {names.map((n, i) => (
            <button
              key={n}
              id={`${baseId}-tab-${i}`}
              type="button"
              role="tab"
              aria-selected={i === index}
              aria-controls={`${baseId}-panel`}
              className="history-tab"
              onClick={() => setSelected(i)}
            >
              {n}
            </button>
          ))}
        </div>
        <button type="button" className="link-button history-column__close" onClick={onClose}>
          Close
        </button>
      </div>
      <div
        id={`${baseId}-panel`}
        role="tabpanel"
        aria-labelledby={`${baseId}-tab-${index}`}
        className="history-column__panel"
      >
        <HistoryPanel
          title={`${displayName}'s history`}
          records={history.records}
          balance={player?.balance ?? null}
          loading={history.loading}
          error={history.error}
          onRefresh={history.refresh}
        />
      </div>
    </aside>
  )
}
