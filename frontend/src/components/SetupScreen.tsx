import { useId, useState } from 'react'
import { NAME_MAX_LENGTH, cleanName, nameError } from '../players'

interface SetupScreenProps {
  onStart: (names: string[]) => void
}

/** First visit: ask for the players' names. A second player is optional. */
export function SetupScreen({ onStart }: SetupScreenProps) {
  const [names, setNames] = useState<string[]>([''])
  const [submitted, setSubmitted] = useState(false)
  const baseId = useId()

  const errors = names.map((name, i) => nameError(name, names.slice(0, i)))
  const valid = errors.every((e) => e === null)

  const update = (index: number, value: string) =>
    setNames((prev) => prev.map((n, i) => (i === index ? value : n)))

  return (
    <main className="setup">
      <form
        className="setup__card"
        onSubmit={(e) => {
          e.preventDefault()
          setSubmitted(true)
          if (valid) onStart(names.map(cleanName))
        }}
      >
        <h2>Who's playing?</h2>
        <p className="setup__hint">
          Use the same name as before to pick up your balance and history.
        </p>

        {names.map((name, i) => {
          const id = `${baseId}-${i}`
          const showError = (submitted || name !== '') && errors[i] !== null
          return (
            <div key={i} className="setup__field">
              <label htmlFor={id}>Player {i + 1} name</label>
              <div className="name-form__row">
                <input
                  id={id}
                  value={name}
                  maxLength={NAME_MAX_LENGTH + 10}
                  autoComplete="off"
                  aria-invalid={showError}
                  aria-describedby={showError ? `${id}-error` : undefined}
                  onChange={(e) => update(i, e.target.value)}
                />
                {i === 1 && (
                  <button
                    type="button"
                    className="btn btn--small btn--ghost"
                    onClick={() => setNames((prev) => prev.slice(0, 1))}
                  >
                    Remove
                  </button>
                )}
              </div>
              {showError && (
                <p id={`${id}-error`} className="name-form__error" role="alert">
                  {errors[i]}
                </p>
              )}
            </div>
          )
        })}

        <div className="setup__actions">
          {names.length === 1 && (
            <button
              type="button"
              className="btn btn--ghost"
              onClick={() => setNames((prev) => [...prev, ''])}
            >
              Add player 2
            </button>
          )}
          <button type="submit" className="btn btn--deal">
            Sit down
          </button>
        </div>
      </form>
    </main>
  )
}
