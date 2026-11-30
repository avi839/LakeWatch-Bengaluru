// Mask shapes (our own outlines, in the same spirit as the stepped "pixel" frames of the reference design).

const svgUrl = (viewBox: string, d: string) =>
  `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='${viewBox}'><path d='${d}' fill='black'/></svg>`)}")`;

/** Stepped, pixel-edged frame for the hero map (1030 x 701). */
export const PIXEL_FRAME = svgUrl(
  "0 0 1030 701",
  "M300 0H520V24H610V0H790V24H880V48H960V96H1000V150H1030V260H1006V330H1030V470H1006V560H980V630H900V660H820V701H560V676H470V701H300V676H200V650H110V620H60V560H24V470H0V300H24V200H48V120H96V72H160V40H240V16H300Z",
);

/** Chamfered card frames for the creme section images (776 x 830). */
export const CARD_FRAMES = [
  svgUrl("0 0 776 830", "M90 0H766A10 10 0 0 1 776 10V730L700 806V820A10 10 0 0 1 690 830H10A10 10 0 0 1 0 820V330L90 250Z"),
  svgUrl("0 0 776 830", "M10 60H300L360 0H766A10 10 0 0 1 776 10V620L600 830H10A10 10 0 0 1 0 820V70A10 10 0 0 1 10 60Z"),
  svgUrl("0 0 776 830", "M10 0H686L776 90V820A10 10 0 0 1 766 830H420L360 770H10A10 10 0 0 1 0 760V10A10 10 0 0 1 10 0Z"),
];
