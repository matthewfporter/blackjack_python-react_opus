import { useId, useState } from 'react'
import { NAME_MAX_LENGTH, cleanName, nameError } from '../players'

interface NameFormProps {
  label: string
  initial?: string
  /** Names already taken at the table (compared ignoring case and spacing). */
  taken?: string[]
  submitLabel: string
  onSubmit: (name: string) => void
  onCancel?: () => void
}

export function NameForm({
  label,
  initial = '',
  taken = [],
  submitLabel,
  onSubmit,
  onCancel,
}: NameFormProps) {
  const [value, setValue] = useState(initial)
  const [touched, setTouched] = useState(false)
  const inputId = useId()
  const errorId = useId()
  const error = nameError(value, taken)
  const showError = touched && error !== null

  return (
    <form
      className="name-form"
      onSubmit={(e) => {
        e.preventDefault()
        setTouched(true)
        if (error === null) onSubmit(cleanName(value))
      }}
    >
      <label htmlFor={inputId}>{label}</label>
      <div className="name-form__row">
        <input
          id={inputId}
          value={value}
          maxLength={NAME_MAX_LENGTH + 10}
          autoComplete="off"
          aria-invalid={showError}
          aria-describedby={showError ? errorId : undefined}
          onChange={(e) => {
            setValue(e.target.value)
            setTouched(true)
          }}
        />
        <button type="submit" className="btn btn--small btn--deal">
          {submitLabel}
        </button>
        {onCancel && (
          <button type="button" className="btn btn--small btn--ghost" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
      {showError && (
        <p id={errorId} className="name-form__error" role="alert">
          {error}
        </p>
      )}
    </form>
  )
}
