import { beforeEach, describe, expect, it } from 'vitest'
import { cleanName, loadSavedNames, nameError, nameKey, saveNames } from './players'

describe('player names', () => {
  it('cleans and compares names ignoring case and spacing', () => {
    expect(cleanName('  Alice   Smith ')).toBe('Alice Smith')
    expect(nameKey(' ALICE ')).toBe(nameKey('alice'))
  })

  it.each([
    ['', [], 'Enter a name'],
    ['   ', [], 'Enter a name'],
    ['x'.repeat(31), [], 'Use at most 30 characters'],
    ['alice', ['Alice'], "'alice' is already playing; choose a different name"],
    ['Bob', ['Alice'], null],
  ])('validates %j against %j', (name, taken, expected) => {
    expect(nameError(name, taken)).toBe(expected)
  })
})

describe('saved names', () => {
  beforeEach(() => localStorage.clear())

  it('round-trips through localStorage', () => {
    saveNames(['Alice', 'Bob'])
    expect(loadSavedNames()).toEqual(['Alice', 'Bob'])
  })

  it('drops invalid, duplicate and extra entries', () => {
    localStorage.setItem('blackjack.players', JSON.stringify(['Alice', 'ALICE', '', 'Bob', 'Cy']))
    expect(loadSavedNames()).toEqual(['Alice', 'Bob'])
  })

  it('ignores corrupt storage', () => {
    localStorage.setItem('blackjack.players', '{not json')
    expect(loadSavedNames()).toEqual([])
  })
})
