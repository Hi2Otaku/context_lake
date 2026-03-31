// Deterministic HSL color palette for blueprint nodes.
// 12 hues evenly spaced at 65% saturation with light/dark theme lightness variants.

export const PALETTE_HUES = Array.from({ length: 12 }, (_, i) => i * 30);
// [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330]

/** Deterministic string hash (djb2-style). */
function hashString(str: string): number {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = ((hash << 5) - hash + str.charCodeAt(i)) | 0;
  }
  return Math.abs(hash);
}

/**
 * Returns deterministic HSL colors for a blueprint node based on its identifier.
 *
 * @param identifier - Blueprint identifier string (hashed to select hue)
 * @param isDark - Whether dark theme is active (toggles lightness values)
 * @returns Object with `fill`, `accent`, and `border` HSL color strings
 */
export function getBlueprintColor(
  identifier: string,
  isDark: boolean
): {
  fill: string;
  accent: string;
  border: string;
} {
  const hue = PALETTE_HUES[hashString(identifier) % 12];
  const s = 65;
  return {
    fill: `hsl(${hue}, ${s}%, ${isDark ? 20 : 95}%)`,
    accent: `hsl(${hue}, ${s}%, ${isDark ? 70 : 50}%)`,
    border: `hsl(${hue}, ${s}%, ${isDark ? 35 : 80}%)`,
  };
}
