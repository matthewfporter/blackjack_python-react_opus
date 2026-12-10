import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { BetControls, MAX_BET, MIN_BET } from './BetControls'

describe('BetControls', () => {
  it('adds a chip to the current bet', async () => {
    const onChange = vi.fn()
    render(<BetControls bet={10} onChange={onChange} disabled={false} />)
    await userEvent.click(screen.getByRole('button', { name: 'Add 25 to bet' }))
    expect(onChange).toHaveBeenCalledWith(35)
  })

  it('caps the bet at the maximum', async () => {
    const onChange = vi.fn()
    render(<BetControls bet={MAX_BET - 100} onChange={onChange} disabled={false} />)
    await userEvent.click(screen.getByRole('button', { name: 'Add 500 to bet' }))
    expect(onChange).toHaveBeenCalledWith(MAX_BET)
  })

  it('resets to the minimum', async () => {
    const onChange = vi.fn()
    render(<BetControls bet={250} onChange={onChange} disabled={false} />)
    await userEvent.click(screen.getByRole('button', { name: 'Reset bet' }))
    expect(onChange).toHaveBeenCalledWith(MIN_BET)
  })

  it.each([
    ['0', MIN_BET],
    ['42', 42],
    ['99999', MAX_BET],
  ])('clamps typed value %s to %i', (typed, expected) => {
    const onChange = vi.fn()
    render(<BetControls bet={10} onChange={onChange} disabled={false} />)
    fireEvent.change(screen.getByLabelText('Bet amount'), { target: { value: typed } })
    expect(onChange).toHaveBeenCalledWith(expected)
  })

  it('locks every control while disabled', () => {
    render(<BetControls bet={10} onChange={vi.fn()} disabled />)
    expect(screen.getByLabelText('Bet amount')).toBeDisabled()
    for (const button of screen.getAllByRole('button')) expect(button).toBeDisabled()
  })

  it('names its controls after the owner when two players are seated', () => {
    render(<BetControls bet={10} onChange={vi.fn()} disabled={false} owner="Alice" />)
    expect(screen.getByLabelText('Bet amount for Alice')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Add 25 to bet for Alice' })).toBeInTheDocument()
  })
})
