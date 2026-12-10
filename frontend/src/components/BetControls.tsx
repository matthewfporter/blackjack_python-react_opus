export const MIN_BET = 1
export const MAX_BET = 10_000
const CHIPS = [5, 25, 100, 500] as const

interface BetControlsProps {
  bet: number
  onChange: (bet: number) => void
  disabled: boolean
  /** Whose bet this is; makes control names unique when two players are seated. */
  owner?: string
  /** Smaller controls with the legend kept for screen readers, for use inside a seat. */
  compact?: boolean
}

const clamp = (value: number) => Math.min(MAX_BET, Math.max(MIN_BET, Math.round(value)))

export function BetControls({ bet, onChange, disabled, owner, compact = false }: BetControlsProps) {
  const forOwner = owner ? ` for ${owner}` : ''
  return (
    <fieldset className={`bet ${compact ? 'bet--compact' : ''}`} disabled={disabled}>
      <legend className={compact ? 'visually-hidden' : undefined}>Bet{forOwner}</legend>
      <div className="bet__row">
        <label className="bet__input">
          <span className="visually-hidden">Bet amount{forOwner}</span>
          <input
            type="number"
            inputMode="numeric"
            min={MIN_BET}
            max={MAX_BET}
            step={1}
            value={bet}
            onChange={(e) => {
              const value = Number(e.target.value)
              if (Number.isFinite(value)) onChange(clamp(value))
            }}
          />
        </label>
        <div className="bet__chips">
          {CHIPS.map((chip) => (
            <button
              key={chip}
              type="button"
              className={`chip chip--${chip}`}
              onClick={() => onChange(clamp(bet + chip))}
              aria-label={`Add ${chip} to bet${forOwner}`}
            >
              +{chip}
            </button>
          ))}
          <button
            type="button"
            className="chip chip--clear"
            onClick={() => onChange(MIN_BET)}
            aria-label={`Reset bet${forOwner}`}
          >
            Reset
          </button>
        </div>
      </div>
    </fieldset>
  )
}
