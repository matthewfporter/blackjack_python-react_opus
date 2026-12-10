import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ComponentProps } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { gameApi } from '../api/client'
import { playerHand, seat } from '../test/fixtures'
import { TableSeat } from './TableSeat'

vi.mock('../api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api/client')>()
  return { ...actual, gameApi: { player: vi.fn() } }
})

const api = vi.mocked(gameApi)

beforeEach(() => {
  vi.resetAllMocks()
  api.player.mockImplementation(async (name) => ({ name, balance: 583, exists: name === 'Matt' }))
})

const renderSeat = (props: Partial<ComponentProps<typeof TableSeat>> = {}) => {
  const all = {
    index: 0,
    name: 'Matt',
    otherNames: ['Alice'],
    roundSeat: null,
    inPlay: false,
    activeHand: null,
    bet: 10,
    onBetChange: vi.fn(),
    locked: false,
    refreshKey: 0,
    onRename: vi.fn(),
    onLeave: vi.fn(),
    ...props,
  }
  render(<TableSeat {...all} />)
  return all
}

describe('TableSeat', () => {
  it('shows the balance and bet controls between rounds', async () => {
    renderSeat()
    const region = screen.getByRole('region', { name: 'Player 1: Matt' })
    expect(await screen.findByText('583')).toBeInTheDocument()
    expect(screen.getByLabelText('Bet amount for Matt')).toHaveValue(10)
    expect(screen.getByRole('button', { name: 'Remove player 1' })).toBeEnabled()
    expect(region).not.toHaveAttribute('aria-current')
  })

  it('marks a new player', async () => {
    renderSeat({ name: 'Zoe' })
    expect(await screen.findByText('New')).toBeInTheDocument()
  })

  it('shows the bet, cards and turn while in play, and hides the bet controls', async () => {
    renderSeat({ roundSeat: seat('Matt', { bet: 25, balance: 583 }), inPlay: true, activeHand: 0 })
    const region = screen.getByRole('region', { name: 'Player 1: Matt' })
    expect(region).toHaveAttribute('aria-current', 'true')
    expect(region).toHaveClass('seat--active')
    expect(screen.getByText('Turn')).toBeInTheDocument()
    expect(screen.getByText('25')).toBeInTheDocument()
    expect(screen.getAllByRole('img')).toHaveLength(2)
    expect(screen.queryByLabelText('Bet amount for Matt')).not.toBeInTheDocument()
    await screen.findByText('583')
  })

  it("dims a player who is waiting for another player's turn", () => {
    renderSeat({ roundSeat: seat('Matt'), inPlay: true, activeHand: null })
    expect(screen.getByRole('region', { name: 'Player 1: Matt' })).toHaveClass('seat--waiting')
    expect(screen.queryByText('Turn')).not.toBeInTheDocument()
  })

  it('takes the balance from the finished round and shows the result', async () => {
    renderSeat({
      roundSeat: seat('Matt', { outcome: 'WIN', score_delta: 10, balance: 1010 }),
    })
    expect(screen.getByRole('status')).toHaveTextContent('Win +10')
    expect(screen.getByText('1,010')).toBeInTheDocument()
    // The lookup (583) lands later but the round's figure still wins.
    await vi.waitFor(() => expect(api.player).toHaveBeenCalled())
    expect(screen.getByText('1,010')).toBeInTheDocument()
  })

  it('labels split hands and highlights the one being played', () => {
    renderSeat({
      roundSeat: seat('Matt', {
        hands: [playerHand(['8S', '3C'], 11), playerHand(['8D', '9C'], 17)],
      }),
      inPlay: true,
      activeHand: 1,
    })
    expect(screen.getByRole('region', { name: "Matt hand 2's hand" })).toHaveAttribute(
      'aria-current',
      'step',
    )
    expect(screen.getByRole('region', { name: "Matt hand 1's hand" })).not.toHaveAttribute(
      'aria-current',
    )
  })

  it('renames, refusing a name another player has', async () => {
    const { onRename } = renderSeat()
    await userEvent.click(screen.getByRole('button', { name: 'Change name for player 1' }))
    const input = screen.getByLabelText('New name for player 1')
    await userEvent.clear(input)
    await userEvent.type(input, 'alice')
    await userEvent.click(screen.getByRole('button', { name: 'Switch' }))
    expect(screen.getByRole('alert')).toHaveTextContent('already playing')
    expect(onRename).not.toHaveBeenCalled()

    await userEvent.clear(input)
    await userEvent.type(input, 'Zoe')
    await userEvent.click(screen.getByRole('button', { name: 'Switch' }))
    expect(onRename).toHaveBeenCalledWith('Zoe')
  })
})
