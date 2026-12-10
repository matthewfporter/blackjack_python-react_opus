import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { record } from '../test/fixtures'
import { HistoryPanel } from './HistoryPanel'

const baseProps = { loading: false, error: null, onRefresh: () => {} }

describe('HistoryPanel', () => {
  it('lists past hands with outcome, delta and balance', () => {
    render(
      <HistoryPanel
        {...baseProps}
        balance={995}
        records={[
          record({ id: 2, outcome: 'LOSS', score_delta: -25, bet: 25, balance: 995 }),
          record({ id: 1, outcome: 'BLACKJACK', score_delta: 15, balance: 1020 }),
        ]}
      />,
    )

    const items = screen.getAllByRole('listitem')
    expect(items).toHaveLength(2)
    expect(within(items[0]).getByText('Loss')).toBeInTheDocument()
    expect(within(items[0]).getByText('−25')).toHaveClass('delta--down')
    expect(within(items[0]).getByText('Bet 25')).toBeInTheDocument()
    expect(within(items[1]).getByText('Blackjack')).toBeInTheDocument()
    expect(within(items[1]).getByText('+15')).toHaveClass('delta--up')
    expect(within(items[1]).getByText(/You 18: 10♠ 8♦/)).toBeInTheDocument()
  })

  it('shows the running balance and win rate', () => {
    render(
      <HistoryPanel
        {...baseProps}
        balance={1234}
        records={[record({ id: 2, outcome: 'LOSS' }), record({ id: 1, outcome: 'WIN' })]}
      />,
    )
    expect(screen.getByText('1,234')).toHaveClass('history__balance')
    expect(screen.getByText('50%')).toBeInTheDocument()
  })

  it('says when there is no history yet', () => {
    render(<HistoryPanel {...baseProps} balance={1000} records={[]} />)
    expect(screen.getByText('No hands played yet.')).toBeInTheDocument()
  })

  it('shows load errors', () => {
    render(<HistoryPanel {...baseProps} balance={null} records={[]} error="Server down" />)
    expect(screen.getByRole('alert')).toHaveTextContent('Server down')
  })

  it('refreshes on demand', async () => {
    const onRefresh = vi.fn()
    render(<HistoryPanel {...baseProps} balance={1000} records={[]} onRefresh={onRefresh} />)
    await userEvent.click(screen.getByRole('button', { name: 'Refresh Score History' }))
    expect(onRefresh).toHaveBeenCalledOnce()
  })

  it('groups the two hands of a split round into one entry', () => {
    const round = 'b3f1c2d4-0000-4000-8000-000000000001'
    const other = 'b3f1c2d4-0000-4000-8000-000000000002'
    render(
      <HistoryPanel
        {...baseProps}
        balance={1000}
        records={[
          record({
            id: 3,
            round_id: round,
            hand_number: 2,
            player_hand: ['QD', '7D'],
            player_score: 17,
            outcome: 'LOSS',
            score_delta: -10,
            balance: 1000,
          }),
          record({
            id: 2,
            round_id: round,
            hand_number: 1,
            player_hand: ['KS', '9C'],
            player_score: 19,
            outcome: 'WIN',
            score_delta: 10,
            balance: 1010,
          }),
          record({ id: 1, round_id: other, outcome: 'WIN', score_delta: 10, balance: 1000 }),
        ]}
      />,
    )

    const items = screen.getAllByRole('listitem')
    expect(items).toHaveLength(2)
    const split = within(items[0])
    expect(split.getByText('Split')).toHaveClass('tag--split')
    expect(split.getByText('±0')).toBeInTheDocument()
    expect(split.getByTitle('Hand 1')).toHaveTextContent('Hand 1 19: K♠ 9♣ Win +10')
    expect(split.getByTitle('Hand 2')).toHaveTextContent('Hand 2 17: Q♦ 7♦ Loss −10')
    expect(split.getByText('Bet 20')).toBeInTheDocument()
    expect(split.getByText('Balance 1,000')).toBeInTheDocument()
    expect(within(items[1]).getByText('Win')).toBeInTheDocument()
  })

  it('uses the given title', () => {
    render(<HistoryPanel {...baseProps} title="Alice's history" balance={1000} records={[]} />)
    expect(screen.getByRole('region', { name: "Alice's history" })).toBeInTheDocument()
  })
})
