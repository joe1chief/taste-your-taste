/** Generate the repository's illustrative SVGs without network or workspace scans. */
const fs = require('node:fs');
const path = require('node:path');
const { MASTER_PERSONAS, generateDnaCardSvg } = require('../src/dna');
const { generateTaxReceiptSvg } = require('../src/tax');
const { generateBadgeSvg, generateCardSvg } = require('../src/card');

const previews = {
  'taste-dna.svg': generateDnaCardSvg({
    author: 'demo',
    repoName: 'sample-workspace',
    genotype: 'STPZ',
    mbtiTitle: 'INTJ-A // Surgical Stdlib Purist',
    chronotype: 'Illustrative specimen',
    genes: [['karpathy', 52], ['antfu', 25], ['stripe', 23]]
      .map(([person, percent]) => ({ ...MASTER_PERSONAS[person], percent })),
    git: { commitCount: 77 },
    code: { hasZeroDeps: true, medianFnLoc: 17, testRatio: 0.15 },
  }),
  'taste-tax.svg': generateTaxReceiptSvg({
    targetName: 'CLAUDE.md (example)',
    model: { id: 'opus' },
    turnsPerDay: 150,
    stepsPerTurn: 3,
    annualInjections: 164250,
    totalWastedTokens: 62,
    originalTokens: 168,
    wastePercent: 36.9,
    totalAnnualUsd: 153.7,
    icedAmericanos: 31,
    taxFree: false,
    items: [
      { label: 'POLITENESS TAX', hint: '"please / kindly" x6', count: 6, wastedTokens: 20, annualUsd: 48.2 },
      { label: 'PLATITUDE FLUFF', hint: '"write clean code" x3', count: 3, wastedTokens: 29, annualUsd: 71.5 },
      { label: 'APOLOGY & MANNERS TAX', hint: '"apologize / friendly" x2', count: 2, wastedTokens: 13, annualUsd: 34 },
    ],
  }),
  'taste-card.svg': generateCardSvg({ user: 'demo', style: 'antfu', tone: 'karpathy', score: 96, demo: true }),
  'taste-badge.svg': generateBadgeSvg({ type: 'tax', taxUsd: 0 }),
};

const check = process.argv.includes('--check');
for (const [name, svg] of Object.entries(previews)) {
  const file = path.resolve(__dirname, '..', name);
  const expected = `${svg}\n`;
  if (!check) {
    fs.writeFileSync(file, expected, 'utf8');
  } else if (!fs.existsSync(file) || fs.readFileSync(file, 'utf8') !== expected) {
    console.error(`Preview is out of date: ${name}`);
    process.exitCode = 1;
  }
}
