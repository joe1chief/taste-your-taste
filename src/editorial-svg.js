/** Dependency-free SVG renderers for the default archival editorial theme. */
const { palette, fonts } = require('./almanac-tokens');

const INK = palette['ink-primary'];
const MUTED = palette['ink-muted'];
const NAVY = palette['accent-cobalt'];
const SLATE = palette['accent-steel'];
const GRID = palette['border-grid'];
const AXIS_TEXT = palette['ink-muted'];
const HAIR = palette['border-hairline'];
const INNER = palette['border-grid'];
const NUMERALS = 'font-variant-numeric:lining-nums tabular-nums;font-feature-settings:"lnum" 1,"tnum" 1';
const PLATE = palette['bg-plate'];
const PAPER = palette['bg-page'];
const WHITE = palette['bg-surface'];
const PLUM = palette['accent-plum'];
const PLUM_WASH = palette['bg-plate-plum'];
const RUBRIC = palette['accent-terracotta'];

const escape = (value) => Array.from(String(value ?? '')).filter((ch) => {
  const cp = ch.codePointAt(0);
  return cp === 9 || cp === 10 || cp === 13
    || (cp >= 32 && cp <= 0xd7ff) || (cp >= 0xe000 && cp <= 0xfffd) || cp >= 0x10000;
}).join('').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const outline = (x, y, w, h, fill = 'none', border = HAIR, radius = 0) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}"${radius ? ` rx="${radius}"` : ''} fill="${fill}" stroke="${border}"/>`;
const rule = (x1, y1, x2, y2, color = HAIR, extra = '') =>
  `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}"${extra}/>`;
const text = (x, y, value, { size = 11, font = 'mono', color = INK, anchor = 'start', weight = 500, width } = {}) => {
  const str = String(value ?? '—').replace(/\s+/g, ' ').trim();
  const estimate = Array.from(str).reduce((sum, ch) => {
    if (ch.codePointAt(0) > 0xff) return sum + 1.12;
    if (font === 'mono') return sum + 0.64;
    if ('MW'.includes(ch)) return sum + 0.96;
    if ('il .:/'.includes(ch)) return sum + 0.34;
    return sum + (ch === ch.toUpperCase() ? 0.76 : 0.57);
  }, 0) * size;
  const fit = width && estimate > width ? ` textLength="${width}" lengthAdjust="spacingAndGlyphs"` : '';
  return `<text x="${x}" y="${y}" font-family="${escape(fonts[font])}" font-size="${size}" font-weight="${weight}" fill="${color}" text-anchor="${anchor}"${fit}>${escape(str)}</text>`;
};
const asset = (w, h, title, body) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${escape(title)}" data-theme="almanac">
  <title>${escape(title)}</title>
  <style>text{${NUMERALS}}</style>
  ${body.filter(Boolean).join('\n  ')}
</svg>`;
const frame = (w, h, inner = 'none') => [outline(.5, .5, w - 1, h - 1, PAPER, HAIR, 2), outline(5.5, 5.5, w - 11, h - 11, inner, INNER)];
const isEditorial = (theme) => !theme || ['almanac', 'editorial'].includes(String(theme).toLowerCase());
const currency = (value) => `$${Number(value || 0).toFixed(2)}`;

function renderDna(profile) {
  const { author, repoName, genotype, mbtiTitle, chronotype, genes, commits, depsLabel, fnLoc, testPct, signature } = profile;
  const colors = [palette['accent-cobalt-vivid'], palette['accent-coral'], palette['accent-plum']];
  const plotX = 154, plotEnd = 456;
  const grid = [0, 25, 50, 75, 100].flatMap(n => {
    const x = plotX + (plotEnd - plotX) * n / 100;
    return [rule(x, 123, x, 196, GRID), text(x, 207, n === 100 ? '100%' : n, { size: 9, anchor: 'middle', color: AXIS_TEXT })];
  });
  const people = genes.slice(0, 3).flatMap((g, i) => {
    const y = 135 + i * 24, percent = Math.max(0, Math.min(100, Number(g.percent) || 0));
    const end = plotX + (plotEnd - plotX) * percent / 100;
    return [
      rule(22, y + 12, 518, y + 12, GRID),
      text(22, y + 4, g.name || g.id, { width: 125 }),
      rule(plotX, y, end, y, colors[i], ` stroke-width="1.5"${i === 2 ? ' stroke-dasharray="3 3"' : ''}`),
      `<circle cx="${end}" cy="${y}" r="3" fill="${colors[i]}"/>`,
      text(518, y + 4, `${percent}%`, { color: NAVY, anchor: 'end' }),
    ];
  });
  const stats = [['COMMITS', commits], ['DEPS', depsLabel], ['FN LOC', fnLoc], ['TESTS', testPct]].map(([label, v], i) => {
    const x = 22 + 124 * i;
    return [
      i ? rule(x, 225, x, 272) : '',
      text(x + 62, 241, label, { size: 9, anchor: 'middle', color: MUTED }),
      text(x + 62, 261, v, { size: 18, font: 'lining', color: NAVY, anchor: 'middle', width: 115 }),
    ].join('\n  ');
  });
  return asset(540, 310, `Developer Code DNA specimen for @${author}`, [
    ...frame(540, 310),
    text(22, 25, 'SPECIMEN 01 // CODE GENOME WRAPPED', { size: 10, color: NAVY, weight: 600, width: 320 }),
    text(518, 25, `GENOME:0x${signature}`, { size: 9, color: MUTED, anchor: 'end' }),
    rule(22, 34, 518, 34, NAVY),
    text(22, 66, genotype, { size: 30, font: 'serif', color: NAVY, width: 96 }),
    text(132, 58, `@${author} / ${repoName}`, { size: 17, font: 'serif', weight: 600, width: 385 }),
    text(132, 76, mbtiTitle, { size: 10, color: MUTED, width: 385 }),
    text(132, 94, chronotype, { size: 9, color: MUTED, width: 385 }),
    text(22, 117, 'HEURISTIC SIMILARITY BY ARCHETYPE', { size: 9, color: NAVY, weight: 600 }),
    ...grid, ...people,
    text(22, 220, 'SOLID · PRIMARY / SECONDARY    DASHED · THIRD', { size: 9, color: MUTED }),
    outline(22, 225, 496, 47, PLATE), ...stats, rule(22, 282, 518, 282),
    text(22, 296, 'npx taste-code dna --write', { size: 10, color: NAVY }),
  ]);
}

function renderTax(report, { signature, paperPoints, barcode }) {
  const items = report.items;
  const h = 400 + items.length * 38;
  const end = 140 + items.length * 38;
  const billing = `${report.turnsPerDay} TURNS/DAY × ${report.stepsPerTurn} STEPS${report.teamSize > 1 ? ` × ${report.teamSize} DEVS` : ''} (${String(report.model?.id || 'AGENT').toUpperCase()})`;
  const totalColor = report.taxFree ? NAVY : RUBRIC;
  const details = items.map((item, i) => {
    const y = 152 + 38 * i;
    return [
      text(44, y, `${item.count}x`, { width: 26 }),
      text(80, y, item.label, { size: 11, weight: 600, width: 208 }),
      text(396, y, currency(item.annualUsd), { anchor: 'end', weight: 600, width: 99 }),
      text(80, y + 15, `${item.hint} (~${item.wastedTokens} tok/turn)`, { size: 9, color: MUTED, width: 312 }),
    ].join('\n  ');
  });
  const dash = ' stroke-dasharray="4 3"';
  return asset(440, h, `AI Slop Tax receipt for ${report.targetName}`, [
    `<polygon points="${paperPoints}" fill="${PAPER}" stroke="${HAIR}"/>`,
    text(220, 52, 'AI Slop Tax Receipt', { size: 25, anchor: 'middle', width: 345 }),
    text(220, 68, 'BUREAU OF CONTEXT WINDOW ECONOMICS', { size: 9, color: MUTED, anchor: 'middle' }),
    text(220, 85, `FILE: ${report.targetName} · #TX-${signature}`, { size: 10, color: MUTED, anchor: 'middle', width: 348 }),
    text(220, 102, billing, { size: 9, color: MUTED, anchor: 'middle', width: 345 }),
    rule(42, 112, 398, 112, HAIR, dash), text(44, 128, 'QTY   TAXABLE PROMPT OFFENSE', { size: 9 }),
    text(396, 128, 'USD / YR', { size: 9, anchor: 'end' }),
    rule(42, 135, 398, 135, HAIR, dash), ...details,
    rule(42, end, 398, end, HAIR, dash),
    text(44, end + 22, 'PROMPT CONTEXT OVERHEAD', { size: 9, color: MUTED }),
    text(396, end + 22, `${report.totalWastedTokens} / ${report.originalTokens} TOK (${report.wastePercent}%)`, { size: 9, anchor: 'end', width: 185 }),
    text(44, end + 40, 'ANNUAL CONTEXT INJECTIONS', { size: 9, color: MUTED }),
    text(396, end + 40, `${Number(report.annualInjections).toLocaleString('en-US')}x / YR`, { size: 9, anchor: 'end', width: 155 }),
    outline(42, end + 53, 356, 62, report.taxFree ? PLATE : palette['bg-plate-terra'], totalColor), outline(46, end + 57, 348, 54, 'none', totalColor),
    text(56, end + 80, 'ANNUAL SLOP TAX', { size: 10, color: totalColor, weight: 600 }),
    text(384, end + 86, `${currency(report.totalAnnualUsd)}/YR`, { size: 24, font: 'lining', anchor: 'end', color: totalColor, width: 200 }),
    text(56, end + 102, report.taxFree ? '0 CUPS WASTED // CERTIFIED TAX-EXEMPT' : `ENOUGH FOR ${report.icedAmericanos} ICED AMERICANOS ($5/CUP)`, { size: 8.5, color: MUTED, width: 320 }),
    rule(42, end + 132, 398, end + 132, HAIR, dash),
    text(220, end + 150, report.taxFree ? 'NO FILLER DETECTED' : 'REVIEW EDITS: npx taste-code prune', { size: 10, color: NAVY, anchor: 'middle' }),
    `<g transform="translate(70,${end + 163})" aria-hidden="true">${barcode}</g>`,
    text(220, end + 207, `TASTE-YOUR-TASTE // ${signature}`, { size: 9, color: MUTED, anchor: 'middle' }),
  ]);
}

function renderCard({ user, style, tone, archetype, score, rating, signature, taxLabel, demo }) {
  const circumference = 2 * Math.PI * 42;
  const dial = Array.from({ length: 40 }, (_, i) => {
    const angle = i * Math.PI / 20;
    const r = i % 5 ? 49 : 46;
    return rule((441 + r * Math.sin(angle)).toFixed(2), (108 - r * Math.cos(angle)).toFixed(2),
      (441 + 54 * Math.sin(angle)).toFixed(2), (108 - 54 * Math.cos(angle)).toFixed(2), SLATE);
  });
  return asset(540, 220, `Editorial taste dossier for @${user}`, [
    ...frame(540, 220, WHITE),
    text(22, 26, `TASTE DOSSIER // @${user}`, { size: 11, color: NAVY, weight: 600, width: 315 }),
    text(431, 26, `SIG:0x${signature}`, { size: 9, color: MUTED, anchor: 'end', width: 88 }),
    outline(442, 12, 76, 20, PLATE, NAVY),
    text(480, 26, demo ? 'SPECIMEN' : 'VERIFIED', { color: NAVY, anchor: 'middle', size: 9 }),
    rule(22, 39, 518, 39, NAVY), rule(352, 51, 352, 181),
    text(22, 61, 'ARCHETYPE', { size: 9, color: SLATE }),
    text(22, 88, archetype, { size: 25, font: 'serif', color: NAVY, weight: 600, width: 315 }),
    outline(22, 104, 154, 25, PLUM_WASH), outline(184, 104, 154, 25, PLUM_WASH),
    text(32, 121, `--style ${style}`, { size: 10, color: PLUM, width: 135 }),
    text(194, 121, `--tone ${tone}`, { size: 10, color: PLUM, width: 135 }),
    rule(22, 142, 338, 142),
    text(22, 159, taxLabel, { size: 9, color: MUTED, width: 143 }),
    text(338, 159, `DIFF-FIRST CONTRACT · ${rating.tier}`, { size: 9, color: MUTED, anchor: 'end', width: 164 }),
    text(22, 175, `npx taste-code blend --style ${style} --tone ${tone}`, { size: 9, color: NAVY, width: 315 }),
    `<circle cx="441" cy="108" r="54" fill="${PLATE}" stroke="${HAIR}"/>`,
    ...dial,
    `<circle cx="441" cy="108" r="42" fill="${PAPER}" stroke="${HAIR}"/>`,
    `<circle cx="441" cy="108" r="42" fill="none" stroke="${palette['accent-cobalt-vivid']}" stroke-width="3" stroke-dasharray="${(score / 100 * circumference).toFixed(2)} ${circumference.toFixed(2)}" transform="rotate(-90 441 108)"/>`,
    text(441, 114, score, { size: 29, font: 'lining', color: NAVY, anchor: 'middle' }),
    text(441, 130, '/ 100', { size: 9, color: MUTED, anchor: 'middle' }),
    text(441, 178, rating.title.toUpperCase(), { size: 9, color: NAVY, anchor: 'middle', width: 136 }),
    rule(22, 190, 518, 190, NAVY),
    text(22, 204, 'TASTE YOUR TASTE', { size: 9, color: NAVY, weight: 600 }),
    text(518, 204, 'EDITORIAL DOSSIER', { size: 9, color: MUTED, anchor: 'end' }),
  ]);
}

function renderBadge({ label, value }) {
  const labelW = Math.max(70, label.length * 8 + 18);
  const valueW = Math.ceil(Math.max(56, Array.from(value).reduce((w, ch) => w + (ch.codePointAt(0) > 0xff ? 13 : 7.2), 18)));
  const width = labelW + valueW;
  const split = labelW + .5;
  return asset(width, 28, `${label}: ${value}`, [
    outline(.5, .5, width - 1, 27, PLATE, 'none', 2),
    `<path d="M${split} .5H2.5a2 2 0 0 0-2 2v23a2 2 0 0 0 2 2H${split}Z" fill="${NAVY}"/>`,
    outline(.5, .5, width - 1, 27, 'none', HAIR, 2),
    text(labelW / 2, 18, label.toUpperCase(), { size: 11, color: PAPER, anchor: 'middle', weight: 600, width: labelW - 12 }),
    text(labelW + valueW / 2, 18, value, { size: 11, anchor: 'middle', width: valueW - 12 }),
  ]);
}

module.exports = { NUMERALS, isEditorial, renderDna, renderTax, renderCard, renderBadge };
