const numberFormat = new Intl.NumberFormat()

export const formatAmount = (value: number) => numberFormat.format(value)

export const formatDelta = (value: number) =>
  value > 0 ? `+${numberFormat.format(value)}` : value < 0 ? `−${numberFormat.format(-value)}` : '±0'

const timeFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'short', timeStyle: 'short' })

export const formatTime = (iso: string) => timeFormat.format(new Date(iso))
