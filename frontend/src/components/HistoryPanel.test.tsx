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
    await userEvent.click(screen.getByRole('button', { name: 'Refresh' }))
    expect(onRefresh).toHaveBeenCalledOnce()
  })
})
