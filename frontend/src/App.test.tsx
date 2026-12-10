import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, gameApi } from './api/client'
import type { GameState } from './api/types'
import App from './App'
import { finishedState, hand, inPlayState, playerHand, record, seat } from './test/fixtures'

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
      player: vi.fn(),
      history: vi.fn(),
    },
  }
})

const api = vi.mocked(gameApi)
const button = (name: string) => screen.getByRole('button', { name })
const seatNames = (names: string[]) =>
  localStorage.setItem('blackjack.players', JSON.stringify(names))

const BALANCES: Record<string, number> = { matt: 583, alice: 1000 }

beforeEach(() => {
  vi.resetAllMocks()
  localStorage.clear()
  api.state.mockResolvedValue({ game: null })
  api.player.mockImplementation(async (name) => ({
    name,
    balance: BALANCES[name.toLowerCase()] ?? 1000,
    exists: name.toLowerCase() in BALANCES,
  }))
  api.history.mockImplementation(async (name) =>
    name.toLowerCase() === 'matt' ? [record({ id: 57, balance: 583 })] : [],
  )
})

/** Matt (16) and Alice (17) against a dealer 9; Matt's turn. */
const twoSeats = (overrides: Partial<GameState> = {}): GameState =>
  inPlayState({
    seats: [
      seat('Matt', { balance: 583 }),
      seat('Alice', { bet: 35, hands: [playerHand(['10C', '7D'], 17, { bet: 35 })] }),
    ],
    ...overrides,
  })

describe('App: seating players', () => {
  it('asks for names on the first visit, then loads the player', async () => {
    render(<App />)
    await userEvent.type(screen.getByLabelText('Player 1 name'), 'Matt')
    await userEvent.click(button('Sit down'))

    const panel = await screen.findByRole('region', { name: 'Player 1: Matt' })
    expect(await within(panel).findByText('583')).toBeInTheDocument()
    const history = screen.getByRole('complementary', { name: 'Score history' })
    expect(await within(history).findAllByRole('listitem')).toHaveLength(1)
    expect(JSON.parse(localStorage.getItem('blackjack.players') ?? '')).toEqual(['Matt'])
    expect(button('New Hand')).toBeEnabled()
    expect(button('Hit')).toBeDisabled()
  })

  it('remembers returning players and loads each history separately', async () => {
    seatNames(['Matt', 'Alice'])
    render(<App />)

    expect(await screen.findByRole('region', { name: 'Player 2: Alice' })).toBeInTheDocument()
    const panel = screen.getByRole('tabpanel')
    expect(screen.getByRole('tab', { name: 'Matt' })).toHaveAttribute('aria-selected', 'true')
    expect(await within(panel).findAllByRole('listitem')).toHaveLength(1)
    expect(api.history).toHaveBeenCalledWith('Matt')

    await userEvent.click(screen.getByRole('tab', { name: 'Alice' }))
    expect(await within(panel).findByText('No hands played yet.')).toBeInTheDocument()
    expect(api.history).toHaveBeenLastCalledWith('Alice')
    expect(screen.queryByLabelText('Player 1 name')).not.toBeInTheDocument()
  })

  it('adds a second player between rounds, refusing a duplicate name', async () => {
    seatNames(['Matt'])
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'Add player 2' }))
    await userEvent.type(screen.getByLabelText('Player 2 name'), 'MATT')
    await userEvent.click(button('Join'))
    expect(screen.getByRole('alert')).toHaveTextContent("'MATT' is already playing")

    await userEvent.clear(screen.getByLabelText('Player 2 name'))
    await userEvent.type(screen.getByLabelText('Player 2 name'), 'Alice')
    await userEvent.click(button('Join'))
    expect(await screen.findByRole('region', { name: 'Player 2: Alice' })).toBeInTheDocument()
  })

  it('lets a player leave the table', async () => {
    seatNames(['Matt', 'Alice'])
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'Remove player 1' }))
    expect(screen.queryByRole('region', { name: /Matt/ })).not.toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Player 1: Alice' })).toBeInTheDocument()
  })
})

describe('App: a two-player round', () => {
  it('deals with each player\'s own bet', async () => {
    seatNames(['Matt', 'Alice'])
    api.start.mockResolvedValue(twoSeats())
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'Add 25 to bet for Alice' }))
    await userEvent.click(button('New Hand'))

    expect(api.start).toHaveBeenCalledWith([
      { name: 'Matt', bet: 10 },
      { name: 'Alice', bet: 35 },
    ])
    expect(await screen.findByRole('img', { name: 'Face-down card' })).toBeInTheDocument()
  })

  it('passes the turn from one player to the next', async () => {
    seatNames(['Matt', 'Alice'])
    api.start.mockResolvedValue(twoSeats())
    api.stand.mockResolvedValue(twoSeats({ active_seat: 1 }))
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))

    expect(await screen.findByText("Matt's turn")).toBeInTheDocument()
    const matt = screen.getByRole('region', { name: 'Player 1: Matt' })
    const alice = screen.getByRole('region', { name: 'Player 2: Alice' })
    expect(matt).toHaveClass('seat--active')
    expect(matt).toHaveAttribute('aria-current', 'true')
    expect(within(matt).getByText('Turn')).toBeInTheDocument()
    expect(alice).toHaveClass('seat--waiting')
    expect(within(alice).getByText('35')).toBeInTheDocument() // Alice's bet stays on show
    // Bets and names are fixed for the round, so their controls step aside for the cards.
    expect(screen.queryByLabelText('Bet amount for Alice')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Change name for player 1' })).not.toBeInTheDocument()

    await userEvent.click(button('Stand'))
    expect(await screen.findByText("Alice's turn")).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Player 2: Alice' })).toHaveClass('seat--active')
    expect(screen.getByRole('img', { name: 'Face-down card' })).toBeInTheDocument()
  })

  it('shows each player\'s result and reloads balances and histories', async () => {
    seatNames(['Matt', 'Alice'])
    api.start.mockResolvedValue(twoSeats({ active_seat: 1 }))
    api.stand.mockResolvedValue(
      finishedState({
        seats: [
          seat('Matt', { outcome: 'WIN', score_delta: 10, balance: 593 }),
          seat('Alice', { bet: 35, outcome: 'LOSS', score_delta: -35, balance: 965 }),
        ],
      }),
    )
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    await screen.findByText("Alice's turn")
    const playerCalls = api.player.mock.calls.length
    const historyCalls = api.history.mock.calls.length

    await userEvent.click(button('Stand'))

    const matt = screen.getByRole('region', { name: 'Player 1: Matt' })
    const alice = screen.getByRole('region', { name: 'Player 2: Alice' })
    expect(await within(matt).findByRole('status')).toHaveTextContent('Win +10')
    expect(within(alice).getByRole('status')).toHaveTextContent('Loss −35')
    expect(within(matt).getByText('593')).toBeInTheDocument()
    expect(within(alice).getByText('965')).toBeInTheDocument()
    // Each seat's balance, plus the history column's player, balance and hands reload.
    await waitFor(() => expect(api.player.mock.calls.length).toBe(playerCalls + 3))
    expect(api.history.mock.calls.length).toBe(historyCalls + 1)
    expect(button('New Hand')).toBeEnabled()
    expect(button('Change name for player 2')).toBeEnabled()
  })

  it('shows the server\'s duplicate-name error', async () => {
    seatNames(['Matt'])
    api.start.mockRejectedValue(
      new ApiError(422, "Value error, Two players can't both be called 'Matt' in the same round"),
    )
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    expect(await screen.findByText(/can't both be called 'Matt'/)).toBeInTheDocument()
  })
})

describe('App: names and reloads', () => {
  it('changing a name between rounds reloads that history and remembers it', async () => {
    seatNames(['Matt', 'Alice'])
    render(<App />)
    await screen.findByRole('region', { name: 'Player 2: Alice' })
    await userEvent.click(screen.getByRole('tab', { name: 'Alice' }))

    await userEvent.click(button('Change name for player 2'))
    const input = screen.getByLabelText('New name for player 2')
    await userEvent.clear(input)
    await userEvent.type(input, 'Zoe')
    await userEvent.click(button('Switch'))

    expect(await screen.findByRole('region', { name: 'Player 2: Zoe' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Zoe' })).toHaveAttribute('aria-selected', 'true')
    await waitFor(() => expect(api.history).toHaveBeenLastCalledWith('Zoe'))
    expect(api.player).toHaveBeenLastCalledWith('Zoe')
    expect(JSON.parse(localStorage.getItem('blackjack.players') ?? '')).toEqual(['Matt', 'Zoe'])
  })

  it('restores a round in progress after a reload, seating its players', async () => {
    api.state.mockResolvedValue({ game: twoSeats({ active_seat: 1 }) })
    render(<App />) // nothing saved locally: the server's round decides who is seated
    expect(await screen.findByText("Alice's turn")).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Player 1: Matt' })).toBeInTheDocument()
    expect(button('Hit')).toBeEnabled()
    expect(button('New Hand')).toBeDisabled()
  })

  it('resyncs with the server after a conflict', async () => {
    seatNames(['Matt'])
    api.start.mockRejectedValue(new ApiError(409, 'Finish the current round first'))
    render(<App />)
    await screen.findByRole('region', { name: 'Player 1: Matt' })

    api.state.mockResolvedValue({ game: inPlayState() })
    await userEvent.click(button('New Hand'))

    expect(await screen.findByRole('img', { name: 'Face-down card' })).toBeInTheDocument()
    expect(screen.getByText('Finish the current round first')).toBeInTheDocument()
    expect(button('Hit')).toBeEnabled()
  })

  it("can't reach the server", async () => {
    seatNames(['Matt'])
    api.start.mockRejectedValue(new ApiError(0, "Can't reach the game server"))
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    expect(await screen.findByText("Can't reach the game server")).toBeInTheDocument()
  })
})

describe('App: splitting', () => {
  it('splits the active player\'s pair and shows each hand\'s result', async () => {
    seatNames(['Matt'])
    const pair = inPlayState({
      seats: [seat('Matt', { hands: [playerHand(['KS', 'QD'], 20)] })],
      can_split: true,
    })
    const split = inPlayState({
      seats: [
        seat('Matt', {
          bet: 20,
          hands: [playerHand(['KS', '9C'], 19), playerHand(['QD', '7D'], 17)],
        }),
      ],
    })
    api.start.mockResolvedValue(pair)
    api.split.mockResolvedValue(split)
    api.stand.mockResolvedValueOnce({ ...split, active_hand: 1 }).mockResolvedValueOnce(
      finishedState({
        dealer: hand(['10H', '8C'], 18),
        seats: [
          seat('Matt', {
            bet: 20,
            outcome: null,
            score_delta: 0,
            hands: [
              playerHand(['KS', '9C'], 19, { outcome: 'WIN', score_delta: 10 }),
              playerHand(['QD', '7D'], 17, { outcome: 'LOSS', score_delta: -10 }),
            ],
          }),
        ],
      }),
    )
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    expect(await screen.findByText('Hit, stand or split?', { exact: false })).toBeInTheDocument()

    await userEvent.click(button('Split'))
    expect(await screen.findByText(/hand 1 of 2/)).toBeInTheDocument()
    expect(screen.getByRole('region', { name: "Matt hand 1's hand" })).toHaveAttribute(
      'aria-current',
      'step',
    )
    expect(button('Split')).toBeDisabled()

    await userEvent.click(button('Stand'))
    expect(await screen.findByText(/hand 2 of 2/)).toBeInTheDocument()
    await userEvent.click(button('Stand'))

    expect(await screen.findByRole('status')).toHaveTextContent('Split: even ±0')
    expect(screen.getByText('Win +10')).toBeInTheDocument()
    expect(screen.getByText('Loss −10')).toBeInTheDocument()
  })

  it('only enables Split when the active player has a pair', async () => {
    seatNames(['Matt'])
    api.start.mockResolvedValue(inPlayState())
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'New Hand' }))
    await screen.findByRole('img', { name: 'Face-down card' })
    expect(button('Split')).toBeDisabled()
  })
})
