import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { card } from '../test/fixtures'
import { CardBack, PlayingCard } from './PlayingCard'

describe('PlayingCard', () => {
  it('names the card for screen readers', () => {
    render(<PlayingCard card={card('AS')} />)
    expect(screen.getByRole('img', { name: 'Ace of Spades' })).toBeInTheDocument()
  })

  it('shows rank and suit symbol', () => {
    render(<PlayingCard card={card('10H')} />)
    const el = screen.getByRole('img', { name: '10 of Hearts' })
    expect(el).toHaveTextContent('10')
    expect(el).toHaveTextContent('♥')
  })

  it.each([
    ['QH', 'card--red'],
    ['KD', 'card--red'],
    ['JC', 'card--black'],
    ['2S', 'card--black'],
  ])('colours %s with %s', (code, className) => {
    render(<PlayingCard card={card(code)} />)
    expect(screen.getByRole('img')).toHaveClass(className)
  })
})

describe('CardBack', () => {
  it('renders a face-down card without revealing anything', () => {
    render(<CardBack />)
    const el = screen.getByRole('img', { name: 'Face-down card' })
    expect(el).toHaveClass('card--back')
    expect(el).toBeEmptyDOMElement()
  })
})
