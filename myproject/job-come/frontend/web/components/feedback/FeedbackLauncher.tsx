"use client";

import { useTranslations } from "next-intl";
import {
  useEffect,
  useRef,
  useState,
  type PointerEvent as ReactPointerEvent,
} from "react";
import { createPortal } from "react-dom";

import { usePathname, useRouter } from "@/i18n/navigation";

import { useAuth } from "@/lib/auth/AuthProvider";
import {
  clampPosition,
  defaultPosition,
  ICON_SIZE,
  type Position,
} from "@/lib/feedback/launcher-position";

/**
 * Floating, draggable entry point into `/feedback`.
 *
 * Why a free-floating icon instead of the account-menu link: that link only
 * reaches people who already think to open the account menu. A problem
 * worth reporting usually shows up *on top of* some other screen (a broken
 * export, a stuck agent reply) — the entry point needs to be visible from
 * wherever that happens, not one navigation away.
 *
 * Position persists per-browser via localStorage, same idea as the camera
 * panel's drag (`lib/agent-ui-kit/media/CameraPage.tsx`) — users who move it
 * once (e.g. out of the way of content) should not have to move it again
 * every visit.
 */

const STORAGE_KEY = "jc_feedback_launcher_pos_v2";
// Pointer travel below this, in either axis, still counts as a click. Real
// drags move tens of pixels; this only absorbs the jitter a trackpad click
// introduces, so a tap never gets silently eaten as a "drag".
const DRAG_THRESHOLD = 4;

function loadPosition(): Position {
  const viewport = { innerWidth: window.innerWidth, innerHeight: window.innerHeight };
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return defaultPosition(viewport);
    const parsed = JSON.parse(raw) as Partial<Position>;
    if (typeof parsed.x !== "number" || typeof parsed.y !== "number") {
      return defaultPosition(viewport);
    }
    return clampPosition(parsed as Position, viewport);
  } catch {
    return defaultPosition(viewport);
  }
}

export function FeedbackLauncher() {
  const t = useTranslations("workbench.feedback");
  const router = useRouter();
  const pathname = usePathname();
  const { context, loading } = useAuth();

  const [pos, setPos] = useState<Position | null>(null);
  const [dragging, setDragging] = useState(false);
  const [hovered, setHovered] = useState(false);
  const dragRef = useRef<{
    originX: number;
    originY: number;
    startX: number;
    startY: number;
    moved: boolean;
  } | null>(null);

  // Position is read from localStorage only after mount — SSR has no window,
  // and guessing a position server-side just to replace it on hydrate would
  // show a visible jump.
  useEffect(() => {
    setPos(loadPosition());
    function onResize() {
      // Re-clamped on resize: a window that shrinks to phone width has to push the
      // button back out of the composer band, not leave it where the desktop put it.
      setPos((p) =>
        p ? clampPosition(p, { innerWidth: window.innerWidth, innerHeight: window.innerHeight }) : p,
      );
    }
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  function onPointerDown(e: ReactPointerEvent<HTMLButtonElement>) {
    if (e.button !== 0 || !pos) return;
    dragRef.current = { originX: pos.x, originY: pos.y, startX: e.clientX, startY: e.clientY, moved: false };
    e.currentTarget.setPointerCapture(e.pointerId);
  }

  function onPointerMove(e: ReactPointerEvent<HTMLButtonElement>) {
    const drag = dragRef.current;
    if (!drag) return;
    const dx = e.clientX - drag.startX;
    const dy = e.clientY - drag.startY;
    if (!drag.moved && Math.hypot(dx, dy) > DRAG_THRESHOLD) {
      drag.moved = true;
      setDragging(true);
    }
    if (!drag.moved) return;
    setPos(
      clampPosition(
        { x: drag.originX + dx, y: drag.originY + dy },
        { innerWidth: window.innerWidth, innerHeight: window.innerHeight },
      ),
    );
  }

  function onPointerUp(e: ReactPointerEvent<HTMLButtonElement>) {
    const drag = dragRef.current;
    e.currentTarget.releasePointerCapture(e.pointerId);
    dragRef.current = null;
    setDragging(false);
    if (drag?.moved) {
      // A real drag: persist where it landed, do not navigate.
      setPos((p) => {
        if (p) {
          try {
            window.localStorage.setItem(STORAGE_KEY, JSON.stringify(p));
          } catch {
            // Best-effort; a private-browsing quota failure just means the
            // position resets next visit, which is harmless.
          }
        }
        return p;
      });
      return;
    }
    // Not a drag: treat as a click.
    router.push("/feedback");
  }

  if (loading || context?.actor !== "user" || pathname.startsWith("/feedback") || !pos) {
    return null;
  }
  if (typeof document === "undefined") return null;

  return createPortal(
    <button
      type="button"
      aria-label={t("launcherAria")}
      title={t("launcherTitle")}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={onPointerUp}
      onPointerCancel={onPointerUp}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className={`fixed z-[10040] flex touch-none items-center justify-center rounded-full shadow-pop transition-colors ${
        dragging ? "cursor-grabbing" : "cursor-grab"
      } ${
        hovered || dragging
          ? "bg-brand-600 text-white"
          : "bg-surface text-ink-500 ring-1 ring-inset ring-surface-border"
      }`}
      style={{
        left: pos.x,
        top: pos.y,
        width: ICON_SIZE,
        height: ICON_SIZE,
        transitionDuration: dragging ? "0ms" : undefined,
      }}
    >
      <span className={dragging || hovered ? "" : "animate-icon-bounce"}>
        <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} aria-hidden>
          <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16a1 1 0 011 1v10a1 1 0 01-1 1H4a1 1 0 01-1-1V7a1 1 0 011-1z" />
          <path strokeLinecap="round" strokeLinejoin="round" d="M3.4 6.6l8 6a1 1 0 001.2 0l8-6" />
        </svg>
      </span>
    </button>,
    document.body,
  );
}
