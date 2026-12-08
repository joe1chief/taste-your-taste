const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { generateBadgeSvg, generateCardSvg } = require('../src/card');
const { generateDnaCardSvg } = require('../src/dna');
const { generateTaxReceiptSvg } = require('../src/tax');
const { palette } = require('../src/almanac-tokens');

const report = {
  targetName: 'CLAUDE.md',
  model: { id: 'opus' },
  turnsPerDay: 150,
  stepsPerTurn: 3,
  annualInjections: 164250,
  totalWastedTokens: 62,
  originalTokens: 168,
  wastePercent: 36.9,
  totalAnnualUsd: 153.7,
  icedAmericanos: 31,
  items: [{ label: 'APOLOGY & MANNERS TAX', hint: '<example>', count: 2, wastedTokens: 13, annualUsd: 34 }],
};

function audit(svg) {
  assert.match(svg, /^<svg /);
  assert.match(svg, /data-theme="almanac"/);
  assert.match(svg, /<title>/);
  assert.ok(svg.includes(palette['accent-cobalt']));
  assert.doesNotMatch(svg, /feDropShadow|feGaussianBlur|linearGradient|radialGradient/);
  assert.doesNotMatch(svg, /fill="undefined"|NaN/);
}

test('default and explicit almanac renderers are deterministic and use shared tokens', () => {
  const cases = [
    [(theme) => generateDnaCardSvg({ author: 'test & <example>' }, { theme }), /COMMIT[S]|GENOME/],
    [(theme) => generateTaxReceiptSvg(report, { theme }), /\$153\.70\/YR/],
    [(theme) => generateCardSvg({ user: 'test & <example>', score: 96, theme }), /TASTE DOSSIER/],
    [(theme) => generateBadgeSvg({ type: 'archetype', archetype: 'Test & <example>', theme }), /ARCHETYPE/],
  ];
  for (const [render, expected] of cases) {
    const svg = render();
    audit(svg);
    assert.match(svg, expected);
    assert.equal(svg, render('almanac'));
    assert.equal(svg, render('editorial'));
    assert.notEqual(svg, render('cyber'));
    assert.doesNotMatch(render('cyber'), /data-theme="almanac"/);
    assert.match(svg, /&amp;/);
    assert.match(svg, /&lt;example&gt;/);
  }
});

test('default DNA uses grid, dash and endpoint markers for category estimates', () => {
  const svg = generateDnaCardSvg({ author: 'test' });
  assert.match(svg, /HEURISTIC SIMILARITY BY ARCHETYPE/);
  assert.ok(svg.includes(palette['border-grid']));
  assert.match(svg, /<circle[^>]* r="3"/);
  assert.match(svg, /stroke-dasharray="3 3"/);
  assert.doesNotMatch(svg, /polyline|bezier/);
});

test('slop tax zero-item and tax-free rendering retains the exempt message', () => {
  const svg = generateTaxReceiptSvg({
    ...report, totalAnnualUsd: 0, totalWastedTokens: 0, icedAmericanos: 0, taxFree: true, items: [],
  });
  audit(svg);
  assert.match(svg, /CERTIFIED TAX-EXEMPT/);
  assert.match(svg, /\$0\.00\/YR/);
  assert.match(svg, /fill="#faf0ed" stroke="#b54b3c"/);
});

test('serverless endpoints default to almanac and keep explicit legacy themes', () => {
  for (const route of ['dna', 'tax', 'card', 'badge']) {
    const handler = require(`../api/${route}`);
    for (const [query, isDefault] of [['', true], ['?theme=cyber', false]]) {
      const headers = new Map();
      let body;
      const response = { setHeader: (key, value) => headers.set(key, value), end: (svg) => { body = svg; } };
      handler({ url: `/api/${route}${query}` }, response);
      assert.equal(response.statusCode, 200);
      assert.equal(headers.get('Content-Type'), 'image/svg+xml');
      if (isDefault) {
        audit(body);
        const slots = {
          dna: [/stroke="#2470c4"/, /fill="#181619"[^>]*>74%/],
          tax: [/fill="#faf0ed" stroke="#b54b3c"/, /fill="#b54b3c"[^>]*>ANNUAL SLOP TAX/],
          card: [/r="42"[^>]*stroke="#1b4d89"/, /fill="#181619"[^>]*>94</],
          badge: [/fill="#1b4d89"/, /fill="#eaf1f8"/, /stroke="#ddd9d0"/],
        };
        for (const slot of slots[route]) assert.match(body, slot);
      }
      else assert.doesNotMatch(body, /data-theme="almanac"/);
    }
  }
});

test('committed preview fixtures re-generate byte for byte', () => {
  const script = path.join(__dirname, '..', 'scripts', 'generate_editorial_previews.js');
  assert.doesNotThrow(() => execFileSync(process.execPath, [script, '--check']));
});

test('KPI figures use lining glyphs and editorial frames use archival hairlines', () => {
  const dna = generateDnaCardSvg({ author: 'reader', git: { commitCount: 77 }, code: { hasZeroDeps: true, medianFnLoc: 17, testRatio: 0.15 } });
  const tax = generateTaxReceiptSvg(report);
  const card = generateCardSvg({ user: 'reader', score: 96 });
  const badge = generateBadgeSvg({ type: 'tax', taxUsd: 0 });
  for (const svg of [dna, tax, card, badge]) {
    audit(svg);
    assert.match(svg, /font-variant-numeric:lining-nums tabular-nums/);
    assert.match(svg, /font-feature-settings:"lnum" 1,"tnum" 1/);
  }
  for (const [svg, value] of [[dna, /77/], [dna, /0 \(STDLIB\)/], [tax, /\$153\.70\/YR/], [card, /96/]]) {
    const figure = [...svg.matchAll(/<text\b([^>]*)>([^<]*)<\/text>/g)].find(([, , label]) => value.test(label));
    assert.ok(figure && /Times New Roman.*Liberation Serif/.test(figure[1]), String(value));
  }
  assert.match(dna, /<rect x="0\.5" y="0\.5"[^>]*stroke="#ddd9d0"/);
  assert.match(dna, /<rect x="5\.5" y="5\.5"[^>]*stroke="#ece9e2"/);
  assert.match(tax, /<rect x="0\.5" y="0\.5"[^>]*rx="2" fill="#faf9f5" stroke="#ddd9d0"/);
});

test('v2.2 uses text-safe inks on real paper, badge and alert surfaces', () => {
  const luminance = (key) => palette[key].slice(1).match(/../g)
    .map(hex => parseInt(hex, 16) / 255)
    .map(s => s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4)
    .reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
  for (const [ink, paper] of [
    ['ink-primary', 'bg-page'], ['ink-secondary', 'bg-page'], ['ink-muted', 'bg-plate'],
    ['accent-cobalt', 'bg-page'], ['accent-steel', 'bg-plate'], ['accent-plum', 'bg-plate-plum'],
    ['accent-terracotta', 'bg-plate-plum'], ['status-alert-ink', 'status-alert-bg'],
  ]) {
    const [lo, hi] = [luminance(ink), luminance(paper)].sort((a, b) => a - b);
    assert.ok((hi + 0.05) / (lo + 0.05) >= 4.5, ink + ' on ' + paper);
  }
  const svg = generateDnaCardSvg({ author: 'contrast check' });
  assert.match(svg, /stroke="#2470c4"/);
  assert.match(svg, /stroke="#cf6b5b"/);
  assert.match(svg, /stroke="#5c4c69"[^>]+stroke-dasharray/);
  const barInks = Array.from(svg.matchAll(/<line[^>]+stroke="([^"]+)" stroke-width="1.5"/g), match => match[1]);
  assert.deepEqual(barInks, ['#2470c4', '#cf6b5b', '#5c4c69']);
  assert.match(svg, /fill="#181619"[^>]*>\d+%<\/text>/);
  assert.doesNotMatch(svg, /<text[^>]+fill="#(?:cf6b5b|6b9bb3|edb70f)"/i);
});

test('receipt, dossier and badge use the specified v2.2 surfaces', () => {
  const receipt = generateTaxReceiptSvg(report);
  const dossier = generateCardSvg({ score: 96 });
  const badge = generateBadgeSvg({ type: 'tax', taxUsd: 0 });
  assert.match(receipt, /fill="#faf0ed" stroke="#b54b3c"/);
  assert.match(receipt, /fill="none" stroke="#b54b3c"/);
  assert.match(receipt, /fill="#b54b3c"[^>]*>\$153\.70\/YR/);
  assert.match(receipt, /stroke="#ddd9d0" stroke-dasharray="4 3"/);
  assert.match(receipt, /<g transform="translate\(70,\d+\)"[^>]*>.*fill="#181619"/s);
  assert.match(dossier, /rx="2" fill="#faf9f5" stroke="#ddd9d0"/);
  assert.match(dossier, /fill="#ffffff" stroke="#ece9e2"/);
  assert.match(dossier, /fill="#f1eef4" stroke="#ddd9d0"/);
  assert.match(dossier, /fill="#5c4c69"[^>]+>--style /);
  assert.match(dossier, /stroke="#2470c4" stroke-width="3"/);
  assert.match(dossier, /fill="#181619"[^>]*>96<\/text>/);
  assert.match(dossier, /fill="#181619"[^>]*letter-spacing="-.02em"/);
  assert.match(badge, /rx="2" fill="#eaf1f8"/);
  assert.match(badge, /fill="#181619"[^>]*>\$0\.00/);
});
