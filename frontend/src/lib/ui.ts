import { reactive } from "vue";

/** Shared UI state for the chrome (header, menu, cursor, loader, page transition). */
export const ui = reactive({
  loaded: false,          // intro loader finished
  menuOpen: false,
  headerLight: false,     // header sits over a light (creme / yellow) section
  cursor: { visible: false, label: "", dark: false, progress: -1 },
  transitioning: false,
});

/** Directive helper: elements with data-cursor="Label" show the round cursor with that label. */
export function bindCursor(root: Document | HTMLElement = document) {
  const over = (e: Event) => {
    const t = (e.target as HTMLElement | null)?.closest?.("[data-cursor]") as HTMLElement | null;
    if (!t) return;
    ui.cursor.visible = true;
    ui.cursor.label = t.dataset.cursor || "";
    ui.cursor.dark = t.dataset.cursorDark !== undefined;
  };
  const out = (e: Event) => {
    const t = (e.target as HTMLElement | null)?.closest?.("[data-cursor]") as HTMLElement | null;
    const to = (e as MouseEvent).relatedTarget as HTMLElement | null;
    if (t && !(to && t.contains(to))) { ui.cursor.visible = false; ui.cursor.progress = -1; }
  };
  root.addEventListener("pointerover", over);
  root.addEventListener("pointerout", out);
  return () => { root.removeEventListener("pointerover", over); root.removeEventListener("pointerout", out); };
}
