'use strict';

// A repertoire is a list of supported characters, not a font binary.
function check(input, repertoire = null) {
  const rows = Array.isArray(input) ? input : input?.strings;
  if (!Array.isArray(rows)) throw Error('Expected an array or {strings: [...]}');
  const supported = repertoire === null ? null : new Set(repertoire);
  const token = /\x1b[ｲｳ]|%%|%(?:\d+\$)?[-+ #0-9.]*(?:ls|[sdifuxX])|\{[\w.]+\}|<\/?[\w]+[^>]*>|\\[A-Za-z]+\[\d+\]/g;
  function codes(text) {
    const all = text.match(token) || [];
    // Only named and explicitly numbered placeholders can move freely.
    const movable = t => /^(?:\{|%\d+\$)/.test(t);
    return JSON.stringify([all.filter(movable).sort(), all.filter(t => !movable(t))]);
  }
  return rows.flatMap((row, i) => {
    if (typeof row?.src !== 'string' || (row.dst != null && typeof row.dst !== 'string'))
      throw Error('Invalid record at row ' + (i + 1));
    const {src, dst: raw, id, offset} = row;
    const dst = raw ?? '';
    const issues = [];
    let missing = '';
    if (src.trim() && !dst.trim()) issues.push('blank');
    else {
      if (codes(src) !== codes(dst)) issues.push('tokens');
      if (/[ぁ-ゖァ-ヺｦ-ﾝ]/u.test(dst.replace(/\x1b[ｲｳ]/g, ''))) issues.push('kana');
      const lines = s => s.replace(/\r\n?/g, '\n');
      if (lines(src).split('\n').length !== lines(dst).split('\n').length ||
          lines(src).endsWith('\n') !== lines(dst).endsWith('\n')) issues.push('lines');
      if (supported) {
        const chars = new Set(dst.replace(token, '').replace(/\s/g, ''));
        missing = [...chars].filter(c => !supported.has(c)).join('');
        if (missing) issues.push('glyphs');
      }
    }
    return issues.length ? [{row:i + 1, id, offset, issues, missing, src, dst}] : [];
  });
}
if (typeof module !== 'undefined') module.exports = check;
