// Use a measured horizontal span to account for the phone, lens and app crop.
export function framing({ stop, page, width, depth, span }) {
  const gap = stop - page
  const frameWidth = (gap * span) / 12
  const frameDepth = (frameWidth * 3) / 4
  const border = Math.min(frameWidth - width, frameDepth - depth) / 2
  const forSpread = (12 * Math.max(width + 1, ((depth + 1) * 4) / 3)) / span
  const suggested = Math.ceil(page + Math.max(15, forSpread))
  return { gap, frameWidth, frameDepth, border, suggested }
}
