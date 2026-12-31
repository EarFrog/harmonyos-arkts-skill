// 所有坐标都相对同一窗口，单位为 px。缩放系数无单位。
export interface BoxPx {
  x: number
  y: number
  w: number
  h: number
}

export interface CardPose {
  cardWidth: number
  cardHeight: number
  pageWidth: number
  pageHeight: number
  clip: BoxPx
  cardX: number
  cardY: number
  pageX: number
  pageY: number
  scale: number
}

export function cardPose(card: BoxPx, viewport: BoxPx, video: BoxPx, page: BoxPx): CardPose | undefined {
  for (const box of [card, viewport, video, page]) {
    if (![box.x, box.y, box.w, box.h].every((v: number) => Number.isFinite(v)) ||
      box.w <= 0 || box.h <= 0) return undefined
  }
  const left = Math.max(card.x, viewport.x, page.x)
  const top = Math.max(card.y, viewport.y, page.y)
  const right = Math.min(card.x + card.w, viewport.x + viewport.w, page.x + page.w)
  const bottom = Math.min(card.y + card.h, viewport.y + viewport.h, page.y + page.h)
  if (left >= right || top >= bottom) return undefined
  const clip: BoxPx = { x: left - page.x, y: top - page.y, w: right - left, h: bottom - top }
  return {
    cardWidth: card.w,
    cardHeight: card.h,
    pageWidth: page.w,
    pageHeight: page.h,
    clip: clip,
    cardX: card.x - left,
    cardY: card.y - top,
    pageX: card.w / 2 - (video.x - page.x + video.w / 2),
    pageY: card.h / 2 - (video.y - page.y + video.h / 2),
    scale: card.w / video.w
  }
}
