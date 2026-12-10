import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { SetupScreen } from './SetupScreen'

describe('SetupScreen', () => {
  it('seats one player', async () => {
    const onStart = vi.fn()
    render(<SetupScreen onStart={onStart} />)
    await userEvent.type(screen.getByLabelText('Player 1 name'), '  Matt ')
    await userEvent.click(screen.getByRole('button', { name: 'Sit down' }))
    expect(onStart).toHaveBeenCalledWith(['Matt'])
  })

  it('seats two players', async () => {
    const onStart = vi.fn()
    render(<SetupScreen onStart={onStart} />)
    await userEvent.type(screen.getByLabelText('Player 1 name'), 'Matt')
    await userEvent.click(screen.getByRole('button', { name: 'Add player 2' }))
    await userEvent.type(screen.getByLabelText('Player 2 name'), 'Alice')
    await userEvent.click(screen.getByRole('button', { name: 'Sit down' }))
    expect(onStart).toHaveBeenCalledWith(['Matt', 'Alice'])
  })

  it('requires a name', async () => {
    const onStart = vi.fn()
    render(<SetupScreen onStart={onStart} />)
    await userEvent.click(screen.getByRole('button', { name: 'Sit down' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Enter a name')
    expect(onStart).not.toHaveBeenCalled()
  })

  it('refuses the same name for both players, ignoring case', async () => {
    const onStart = vi.fn()
    render(<SetupScreen onStart={onStart} />)
    await userEvent.type(screen.getByLabelText('Player 1 name'), 'Matt')
    await userEvent.click(screen.getByRole('button', { name: 'Add player 2' }))
    await userEvent.type(screen.getByLabelText('Player 2 name'), ' MATT')
    await userEvent.click(screen.getByRole('button', { name: 'Sit down' }))
    expect(screen.getByRole('alert')).toHaveTextContent("'MATT' is already playing")
    expect(onStart).not.toHaveBeenCalled()
  })

  it('can remove the second player again', async () => {
    const onStart = vi.fn()
    render(<SetupScreen onStart={onStart} />)
    await userEvent.type(screen.getByLabelText('Player 1 name'), 'Matt')
    await userEvent.click(screen.getByRole('button', { name: 'Add player 2' }))
    await userEvent.click(screen.getByRole('button', { name: 'Remove' }))
    await userEvent.click(screen.getByRole('button', { name: 'Sit down' }))
    expect(onStart).toHaveBeenCalledWith(['Matt'])
  })
})
