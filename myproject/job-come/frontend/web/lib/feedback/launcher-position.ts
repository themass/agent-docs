/**
 * Where the floating feedback button may sit.
 *
 * Extracted from `FeedbackLauncher` so the arithmetic has a test surface: the component
 * itself needs a DOM, a portal, pointer capture and localStorage, and none of that is
 * what breaks. What breaks is the clamp letting the button land on top of the agent
 * composer — which is invisible in a unit test of the component and obvious on a phone.
 */

export const ICON_SIZE = 44;
export const VIEWPORT_PAD = 12;

/** Agent composer dock (textarea + actions) plus a gap, so the button sits above it. */
export const ABOVE_AGENT_COMPOSER_PX = 168;

/**
 * Below this width the composer's action row wraps to a second line, so the reserve
 * above it has to grow. Measured against the desktop reserve, which was sized for a
 * single-row action strip: at 375px the send/attach/mode controls wrap, and the button
 * ended up over the textarea.
 */
export const NARROW_WIDTH_PX = 640;
export const NARROW_COMPOSER_RESERVE_PX = 216;

export type Position = { x: number; y: number };
export type Viewport = { innerWidth: number; innerHeight: number };

/** How much of the bottom edge belongs to the composer at this viewport width. */
export function bottomReserveFor(viewport: Viewport): number {
  return viewport.innerWidth < NARROW_WIDTH_PX ? NARROW_COMPOSER_RESERVE_PX : VIEWPORT_PAD;
}

export function clampPosition(pos: Position, viewport: Viewport): Position {
  const maxX = Math.max(VIEWPORT_PAD, viewport.innerWidth - ICON_SIZE - VIEWPORT_PAD);
  const maxY = Math.max(
    VIEWPORT_PAD,
    viewport.innerHeight - ICON_SIZE - bottomReserveFor(viewport),
  );
  return {
    x: Math.min(Math.max(VIEWPORT_PAD, pos.x), maxX),
    y: Math.min(Math.max(VIEWPORT_PAD, pos.y), maxY),
  };
}

/**
 * First-visit position: bottom-right, clear of the composer. Kept here so a saved
 * position and a default position are clamped by the same rule — two clamps drifted
 * once already, and the default is the one every phone user sees first.
 */
export function defaultPosition(viewport: Viewport): Position {
  return clampPosition(
    {
      x: viewport.innerWidth - ICON_SIZE - VIEWPORT_PAD,
      y: viewport.innerHeight - ICON_SIZE - ABOVE_AGENT_COMPOSER_PX,
    },
    viewport,
  );
}
