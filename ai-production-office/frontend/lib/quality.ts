/**
 * Rendering quality. "?quality=low" / "?quality=high" (or localStorage office.quality) forces a mode.
 * Without one, phones and tablets get the light mode (no shadows or lamp lights).
 */
export function lowQuality(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const q = new URLSearchParams(window.location.search).get("quality") ?? window.localStorage.getItem("office.quality");
    if (q === "low") return true;
    if (q === "high") return false;
  } catch {}
  try {
    return window.matchMedia("(pointer: coarse)").matches && Math.min(window.innerWidth, window.innerHeight) < 900;
  } catch {
    return false;
  }
}
