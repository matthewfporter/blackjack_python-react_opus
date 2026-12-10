// Mirrors backend/app/players.py. The server validates too; this is for instant feedback.

export const NAME_MAX_LENGTH = 30
export const MAX_PLAYERS = 2
const STORAGE_KEY = 'blackjack.players'

/** Trim and collapse inner whitespace: '  Alice   Smith ' -> 'Alice Smith'. */
export const cleanName = (name: string) => name.trim().split(/\s+/).filter(Boolean).join(' ')

/** Names match regardless of case or spacing. */
export const nameKey = (name: string) => cleanName(name).toLowerCase()

export const sameName = (a: string, b: string) => nameKey(a) === nameKey(b)

/** Returns an error message, or null if the name is fine. */
export function nameError(name: string, otherNames: string[] = []): string | null {
  const cleaned = cleanName(name)
  if (!cleaned) return 'Enter a name'
  if (cleaned.length > NAME_MAX_LENGTH) return `Use at most ${NAME_MAX_LENGTH} characters`
  if (otherNames.some((other) => sameName(other, cleaned))) {
    return `'${cleaned}' is already playing; choose a different name`
  }
  return null
}

/** Seated players are remembered in the browser so a returning visit skips the setup screen. */
export function loadSavedNames(): string[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
    if (!Array.isArray(parsed)) return []
    const names = parsed.filter((n): n is string => typeof n === 'string').map(cleanName)
    const valid = names.filter((n, i) => nameError(n, names.slice(0, i)) === null)
    return valid.slice(0, MAX_PLAYERS)
  } catch {
    return []
  }
}

export function saveNames(names: string[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(names))
  } catch {
    // Storage unavailable (private mode): names just won't be remembered.
  }
}
