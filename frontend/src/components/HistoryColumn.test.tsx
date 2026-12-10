import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { gameApi } from '../api/client'
import { record } from '../test/fixtures'
import { HistoryColumn } from './HistoryColumn'

vi.mock('../api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api/client')>()
  return { ...actual, gameApi: { player: vi.fn(), history: vi.fn() } }
})

const api = vi.mocked(gameApi)

beforeEach(() => {
  vi.resetAllMocks()
  api.player.mockImplementation(async (name) => ({ name, balance: 583, exists: true }))
  api.history.mockImplementation(async (name) => (name === 'Matt' ? [record()] : []))
})

describe('HistoryColumn', () => {
  it("shows one tab per player and switches between their histories", async () => {
    render(<HistoryColumn names={['Matt', 'Alice']} refreshKey={0} open={false} onClose={vi.fn()} />)
    const panel = screen.getByRole('tabpanel')
    expect(screen.getByRole('tab', { name: 'Matt' })).toHaveAttribute('aria-selected', 'true')
    expect(await within(panel).findAllByRole('listitem')).toHaveLength(1)
    expect(within(panel).getByRole('heading', { name: "Matt's history" })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('tab', { name: 'Alice' }))
    expect(screen.getByRole('tab', { name: 'Alice' })).toHaveAttribute('aria-selected', 'true')
    expect(await within(panel).findByText('No hands played yet.')).toBeInTheDocument()
    expect(api.history).toHaveBeenLastCalledWith('Alice')
  })

  it('falls back to the first tab when the selected player leaves', async () => {
    const { rerender } = render(
      <HistoryColumn names={['Matt', 'Alice']} refreshKey={0} open={false} onClose={vi.fn()} />,
    )
    await userEvent.click(screen.getByRole('tab', { name: 'Alice' }))
    rerender(<HistoryColumn names={['Matt']} refreshKey={0} open={false} onClose={vi.fn()} />)
    expect(screen.getByRole('tab', { name: 'Matt' })).toHaveAttribute('aria-selected', 'true')
  })

  it('closes from its own button', async () => {
    const onClose = vi.fn()
    render(<HistoryColumn names={['Matt']} refreshKey={0} open onClose={onClose} />)
    await userEvent.click(screen.getByRole('button', { name: 'Close' }))
    expect(onClose).toHaveBeenCalled()
  })
})
