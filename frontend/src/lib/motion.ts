// Motion system: Lenis smooth scrolling driven by the GSAP ticker, ScrollTrigger kept in
// sync with Lenis, and the house reveal animations (split-line rise, fade-up, counters).
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";
import Lenis from "lenis";

gsap.registerPlugin(ScrollTrigger, SplitText);
// sections build their timelines before the API data has rendered every element
gsap.config({ nullTargetWarn: false });

export { gsap, ScrollTrigger, SplitText };

export const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export const EASE = {
  inOutQuart: "power4.inOut",
  outQuart: "power4.out",
  outCubic: "power3.out",
  inOutCubic: "power3.inOut",
  expo: "expo.inOut",
};

let lenis: Lenis | null = null;

export function initSmoothScroll() {
  if (lenis || reducedMotion()) return lenis;
  lenis = new Lenis({ lerp: 0.1, wheelMultiplier: 1, smoothWheel: true, autoRaf: false, prevent: (node) => !!node.closest("[data-lenis-prevent], .maplibregl-map") });
  lenis.on("scroll", ScrollTrigger.update);
  gsap.ticker.add((t) => lenis?.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
  return lenis;
}

export const getLenis = () => lenis;

export function scrollTop(immediate = true) {
  if (lenis) lenis.scrollTo(0, { immediate, force: true });
  else window.scrollTo(0, 0);
}

export function lockScroll(lock: boolean) {
  if (lenis) (lock ? lenis.stop() : lenis.start());
  document.documentElement.style.overflow = lock ? "hidden" : "";
}

/** Split an element into masked lines and raise them into view. Returns a cleanup function. */
export function revealLines(el: HTMLElement, opts: { delay?: number; scroll?: boolean; stagger?: number; duration?: number } = {}) {
  if (reducedMotion()) return () => {};
  const split = SplitText.create(el, { type: "lines", linesClass: "line", mask: "lines", autoSplit: true,
    onSplit(self) {
      return gsap.from(self.lines, {
        yPercent: 110, duration: opts.duration ?? 1.2, ease: EASE.outQuart, stagger: opts.stagger ?? 0.08, delay: opts.delay ?? 0,
        scrollTrigger: opts.scroll === false ? undefined : { trigger: el, start: "top 88%", once: true },
      });
    },
  });
  return () => split.revert();
}

/** Fade + rise for paragraphs, buttons and windows. */
export function revealUp(targets: gsap.TweenTarget, trigger: Element, opts: { delay?: number; y?: number; stagger?: number } = {}) {
  if (reducedMotion()) return () => {};
  const tw = gsap.from(targets, {
    autoAlpha: 0, y: opts.y ?? 30, duration: 1.2, ease: EASE.outQuart, stagger: opts.stagger ?? 0.08, delay: opts.delay ?? 0,
    scrollTrigger: { trigger, start: "top 85%", once: true },
  });
  return () => { tw.scrollTrigger?.kill(); tw.kill(); };
}

/** Count a number up when it enters the viewport. */
export function countUp(el: HTMLElement, to: number, opts: { digits?: number; prefix?: string; suffix?: string; scroll?: boolean } = {}) {
  const fmt = new Intl.NumberFormat("en-IN", { maximumFractionDigits: opts.digits ?? 0, minimumFractionDigits: opts.digits ?? 0 });
  const write = (v: number) => (el.textContent = `${opts.prefix ?? ""}${fmt.format(v)}${opts.suffix ?? ""}`);
  if (reducedMotion()) { write(to); return () => {}; }
  const o = { v: 0 };
  write(0);
  const tw = gsap.to(o, { v: to, duration: 1.6, ease: EASE.outCubic, onUpdate: () => write(o.v),
    scrollTrigger: opts.scroll === false ? undefined : { trigger: el, start: "top 90%", once: true } });
  return () => { tw.scrollTrigger?.kill(); tw.kill(); };
}

/** Scramble text through mono glyphs before settling (used for HUD readouts). */
export function scramble(el: HTMLElement, text: string, duration = 0.6) {
  if (reducedMotion()) { el.textContent = text; return; }
  const glyphs = "0123456789#%/<>_-+=";
  const o = { p: 0 };
  gsap.to(o, { p: 1, duration, ease: "none", onUpdate: () => {
    const n = Math.floor(o.p * text.length);
    let s = text.slice(0, n);
    for (let i = n; i < text.length; i++) s += text[i] === " " ? " " : glyphs[(Math.random() * glyphs.length) | 0];
    el.textContent = s;
  }, onComplete: () => { el.textContent = text; } });
}
