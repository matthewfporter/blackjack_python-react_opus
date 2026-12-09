import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, gameApi } from './api/client'
import App from './App'
import { finishedState, hand, inPlayState, playerHand, record } from './test/fixtures'

vi.mock('./api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./api/client')>()
  return {
    ...actual,
    gameApi: {
      state: vi.fn(),
      start: vi.fn(),
      hit: vi.fn(),
      stand: vi.fn(),
      split: vi.fn(),
      history: vi.fn(),
    },
  }
})

const api = vi.mocked(gameApi)
const button = (name: string) => screen.getByRole('button', { name })

beforeEach(() => {
  vi.resetAllMocks()
  api.state.mockResolvedValue({ balance: 1000, game: null })
  api.history.mockResolvedValue([])
})

describe('App', () => {
  it('loads the balance and only allows dealing when idle', async () => {
    render(<App />)
    expect(await screen.findAllByText('1,000')).toHaveLength(2) // top bar + history panel
    expect(button('New Hand')).toBeEnabled()
    expect(button('Hit')).toBeDisabled()
    expect(button('Stand')).toBeDisabled()
  })

  it('deals with the chosen bet and hides the dealer hole card', async () => {
    api.start.mockResolvedValue(inPlayState({ bet: 35 }))
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'Add 25 to bet' }))
    await userEvent.click(button('New Hand'))

    expect(api.start).toHaveBeenCalledWith(35)
    expect(await screen.findByRole('img', { name: 'Face-down card' })).toBeInTheDocument()
    expect(screen.getByText('9 + ?')).toBeInTheDocument()
    expect(button('Hit')).toBeEnabled()
    expect(button('New Hand')).toBeDisabled()
    expect(screen.getByLabelText('Bet amount')).toBeDisabled()
  })

  it('finishes the hand on stand, shows the result and refreshes history', async () => {
    api.start.mockResolvedValue(inPlayState())
    api.stand.mockResolvedValue(finishedState())
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    await screen.findByRole('img', { name: 'Face-down card' })

    api.history.mockResolvedValue([record()])
    await userEvent.click(button('Stand'))

    expect(await screen.findByRole('status')).toHaveTextContent('You win+10')
    expect(screen.queryByRole('img', { name: 'Face-down card' })).not.toBeInTheDocument()
    expect(screen.getByText('Bust (26)')).toBeInTheDocument()
    await waitFor(() => expect(screen.getAllByRole('listitem')).toHaveLength(1))
    expect(api.history).toHaveBeenCalledTimes(2)
    expect(button('New Hand')).toBeEnabled()
  })

  it('restores a hand left in progress on the server', async () => {
    api.state.mockResolvedValue({ balance: 990, game: inPlayState({ balance: 990 }) })
    render(<App />)
    expect(await screen.findByRole('img', { name: 'Face-down card' })).toBeInTheDocument()
    expect(button('Hit')).toBeEnabled()
    expect(button('New Hand')).toBeDisabled()
  })

  it('shows API errors', async () => {
    api.start.mockRejectedValue(new ApiError(0, "Can't reach the game server"))
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    expect(await screen.findByText("Can't reach the game server")).toBeInTheDocument()
  })

  it('resyncs with the server after a conflict', async () => {
    api.start.mockRejectedValue(new ApiError(409, 'Finish the current round first'))
    render(<App />)
    await screen.findAllByText('1,000')

    api.state.mockResolvedValue({ balance: 1000, game: inPlayState() })
    await userEvent.click(button('New Hand'))

    expect(await screen.findByRole('img', { name: 'Face-down card' })).toBeInTheDocument()
    expect(screen.getByText('Finish the current round first')).toBeInTheDocument()
    expect(button('Hit')).toBeEnabled()
  })
})


describe('App: splitting', () => {
  const pair = inPlayState({ player_hands: [playerHand(['KS', 'QD'], 20)], can_split: true })
  const splitInPlay = inPlayState({
    bet: 20,
    can_split: false,
    active_hand: 0,
    player_hands: [playerHand(['KS', '9C'], 19), playerHand(['QD', '7D'], 17)],
  })

  it('only enables Split for a pair', async () => {
    api.start.mockResolvedValue(inPlayState())
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    await screen.findByRole('img', { name: 'Face-down card' })
    expect(button('Split')).toBeDisabled()
  })

  it('splits into two hands and highlights the one being played', async () => {
    api.start.mockResolvedValue(pair)
    api.split.mockResolvedValue(splitInPlay)
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    expect(await screen.findByText('Bet 10. Hit, stand or split?')).toBeInTheDocument()

    await userEvent.click(button('Split'))

    expect(api.split).toHaveBeenCalledOnce()
    const first = await screen.findByRole('region', { name: "Hand 1's hand" })
    const second = screen.getByRole('region', { name: "Hand 2's hand" })
    expect(first).toHaveAttribute('aria-current', 'step')
    expect(second).not.toHaveAttribute('aria-current')
    expect(second).toHaveClass('hand--inactive')
    expect(screen.getByText('Bet 20. Playing hand 1 of 2. Hit or stand?')).toBeInTheDocument()
    expect(button('Split')).toBeDisabled()
    expect(screen.getByRole('img', { name: 'Face-down card' })).toBeInTheDocument()
  })

  it('shows each hand\'s result and the combined total when a split round ends', async () => {
    api.start.mockResolvedValue(pair)
    api.split.mockResolvedValue(splitInPlay)
    api.stand
      .mockResolvedValueOnce({ ...splitInPlay, active_hand: 1 })
      .mockResolvedValueOnce(
        finishedState({
          bet: 20,
          outcome: null,
          score_delta: 0,
          balance: 1000,
          dealer: hand(['10H', '8C'], 18),
          player_hands: [
            playerHand(['KS', '9C'], 19, { outcome: 'WIN', score_delta: 10 }),
            playerHand(['QD', '7D'], 17, { outcome: 'LOSS', score_delta: -10 }),
          ],
        }),
      )
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Split' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Stand' }))
    expect(await screen.findByRole('region', { name: "Hand 2's hand" })).toHaveAttribute(
      'aria-current',
      'step',
    )

    await userEvent.click(button('Stand'))

    expect(await screen.findByRole('status')).toHaveTextContent('Split: even±0')
    expect(screen.getByText('Win +10')).toBeInTheDocument()
    expect(screen.getByText('Loss −10')).toBeInTheDocument()
    expect(button('New Hand')).toBeEnabled()
  })
})
