import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { hand } from '../test/fixtures'
import { HandView } from './HandView'

describe('HandView', () => {
  it('shows a card back for the hidden hole card and a partial score', () => {
    render(<HandView title="Dealer" hand={hand(['9H'], 9, { hidden_cards: 1 })} />)
    expect(screen.getByRole('img', { name: '9 of Hearts' })).toBeInTheDocument()
    expect(screen.getByRole('img', { name: 'Face-down card' })).toBeInTheDocument()
    expect(screen.getByText('9 + ?')).toBeInTheDocument()
  })

  it('shows every card and the total when nothing is hidden', () => {
    render(<HandView title="You" hand={hand(['10S', '7C'], 17)} />)
    expect(screen.getAllByRole('img')).toHaveLength(2)
    expect(screen.queryByRole('img', { name: 'Face-down card' })).not.toBeInTheDocument()
    expect(screen.getByText('17')).toBeInTheDocument()
  })

  it('labels soft totals', () => {
    render(<HandView title="You" hand={hand(['AS', '6H'], 17, { soft: true })} />)
    expect(screen.getByText('Soft 17')).toBeInTheDocument()
  })

  it('does not call 21 soft', () => {
    render(<HandView title="You" hand={hand(['AS', 'KH'], 21, { soft: true })} />)
    expect(screen.getByText('21')).toBeInTheDocument()
  })

  it('marks a bust', () => {
    render(<HandView title="You" hand={hand(['10S', '6H', 'KD'], 26)} />)
    expect(screen.getByText('Bust (26)')).toHaveClass('score-badge--bust')
  })

  it('shows empty placeholders before the first deal', () => {
    render(<HandView title="You" hand={null} />)
    expect(screen.queryAllByRole('img')).toHaveLength(0)
    expect(screen.getByRole('region', { name: "You's hand" })).toBeInTheDocument()
  })

  it('marks the active split hand', () => {
    render(<HandView title="Hand 1" hand={hand(['8S', '3C'], 11)} active />)
    const region = screen.getByRole('region', { name: "Hand 1's hand" })
    expect(region).toHaveAttribute('aria-current', 'step')
    expect(region).toHaveClass('hand--active')
  })

  it('shows a per-hand result', () => {
    render(
      <HandView
        title="Hand 2"
        hand={hand(['8D', '10D'], 18)}
        result={{ outcome: 'LOSS', delta: -10 }}
      />,
    )
    expect(screen.getByText('Loss −10')).toHaveClass('tag--loss')
  })
})
