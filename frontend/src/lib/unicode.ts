/**
 * Converts canonical Unicode code-point offsets (from Python backend)
 * into safe substrings in JavaScript (which uses UTF-16 code units).
 * Correctly handles emojis (🚀) and non-BMP characters (𐍈).
 */
export function splitByCodePointSpan(
  text: string,
  startOffset: number,
  endOffset: number
): { before: string; match: string; after: string } {
  const chars = Array.from(text);
  const safeStart = Math.max(0, Math.min(startOffset, chars.length));
  const safeEnd = Math.max(safeStart, Math.min(endOffset, chars.length));

  return {
    before: chars.slice(0, safeStart).join(""),
    match: chars.slice(safeStart, safeEnd).join(""),
    after: chars.slice(safeEnd).join(""),
  };
}
