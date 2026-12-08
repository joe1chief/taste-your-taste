const test = require('node:test');
const assert = require('node:assert/strict');
const {
  selectProjects,
  paginateProjects,
  githubLink,
  rawGithubLink,
  prunePromptClient,
  calculateSlopTaxClient,
  computeDnaClient,
} = require('../docs/gallery.js');

const projects = [
  { repo: 'team/curated', status: 'curated', stars: 5000, language: 'Rust', vibe: 'Careful rules', archetype: 'Defensive Architect', updated_at: null },
  { repo: 'alice/new', status: 'pending_review', stars: 1000, language: 'Python', vibe: 'Fast feedback', archetype: 'Pragmatic Systems', updated_at: '2026-10-10T01:00:00Z' },
  { repo: 'bob/older', status: 'pending_review', stars: 2000, language: 'Python', vibe: 'Small changes', archetype: 'Engineering Craft', updated_at: '2026-10-09T01:00:00Z' },
];

test('recent activity is visible before older and undated curated projects', () => {
  assert.deepEqual(selectProjects(projects).map(p => p.repo), ['alice/new', 'bob/older', 'team/curated']);
  assert.equal(projects[0].repo, 'team/curated');
});

test('collection, language, search and archetype filters compose without promoting entries', () => {
  assert.deepEqual(selectProjects(projects, { status: 'curated' }).map(p => p.repo), ['team/curated']);
  assert.deepEqual(selectProjects(projects, { language: 'Rust' }).map(p => p.repo), ['team/curated']);
  assert.deepEqual(selectProjects(projects, { status: 'discovered', query: ' PYTHON ', archetype: 'Pragmatic Systems' }).map(p => p.repo), ['alice/new']);
  assert.deepEqual(selectProjects(projects, { status: 'curated', query: 'Python' }), []);
});

test('stars and name sorting remain available', () => {
  assert.deepEqual(selectProjects(projects, { sort: 'stars' }).map(p => p.stars), [5000, 2000, 1000]);
  assert.deepEqual(selectProjects(projects, { sort: 'name' }).map(p => p.repo), ['alice/new', 'bob/older', 'team/curated']);
});

test('pagination slices large catalogs cleanly', () => {
  const page = paginateProjects(projects, 2);
  assert.equal(page.items.length, 2);
  assert.equal(page.total, 3);
  assert.equal(page.hasMore, true);
});

test('imported links cannot use script URLs, impersonate GitHub, or include credentials', () => {
  for (const value of [null, 'javascript:alert(1)', 'https://github.com.evil.test/a', 'http://github.com/a', 'https://user:secret@github.com/a']) {
    assert.equal(githubLink(value), null);
  }
  assert.equal(githubLink('https://github.com/alice/new'), 'https://github.com/alice/new');

  for (const badRaw of [null, 'https://evil.test/joe1chief/taste-your-taste/main/AGENTS.md', 'https://raw.githubusercontent.com/other/repo/main/AGENTS.md']) {
    assert.equal(rawGithubLink(badRaw), null);
  }
  assert.equal(
    rawGithubLink('https://raw.githubusercontent.com/joe1chief/taste-your-taste/main/VoiceStudio/AGENTS.md'),
    'https://raw.githubusercontent.com/joe1chief/taste-your-taste/main/VoiceStudio/AGENTS.md'
  );
});

test('client pruner strips politeness fluff while preserving commands and invariants', () => {
  const input = 'Please be helpful and friendly.\nAlways write clean code and follow all best practices.\n- Please run pytest -q\n- Never commit secrets\nThank you!\n';
  const result = prunePromptClient(input, 'balanced');
  assert.ok(!result.prunedContent.includes('helpful and friendly'));
  assert.ok(result.prunedContent.includes('run pytest -q'));
  assert.ok(result.prunedContent.includes('Never commit secrets'));
  assert.ok(result.tokensSaved > 0);
});

test('client slop tax calculator itemizes annual USD waste and certifies tax-free rules', () => {
  const bloated = [
    'You are a world-class expert assistant.',
    'Please be very helpful and friendly.',
    'Please always write clean, readable code and follow all best practices.',
    'If you make a mistake, kindly apologize immediately.',
    'Thank you!',
  ].join('\n');

  const report = calculateSlopTaxClient(bloated, { turnsPerDay: 150, model: 'opus', teamSize: 1 });
  assert.equal(report.taxFree, false);
  assert.ok(report.totalAnnualUsd > 50, `Expected > $50/yr slop tax, got ${report.totalAnnualUsd}`);
  assert.ok(report.icedAmericanos >= 10, `Expected >= 10 Iced Americanos, got ${report.icedAmericanos}`);
  assert.ok(report.items.some(i => i.label === 'POLITENESS TAX'));
  assert.ok(report.items.some(i => i.label === 'PLATITUDE FLUFF'));

  const clean = '- Run `npm test` before commit.\n- Never introduce external dependencies.\n';
  const cleanReport = calculateSlopTaxClient(clean, { turnsPerDay: 150, model: 'opus' });
  assert.equal(cleanReport.taxFree, true);
  assert.equal(cleanReport.totalAnnualUsd, 0);
});

test('client DNA sequencer computes 100% normalized master mix and personal CLAUDE.md', () => {
  const dna = computeDnaClient({
    user: 'joe1chief',
    repo: 'micro-llm',
    language: 'Python',
    deps: 0,
    fnLoc: 18,
    depth: 1,
    testPct: 25,
    strictTypes: true,
    gitLog: 'a12b34c feat: pure tensor loop\nb23c45d test: verify gradients',
  });
  const sum = dna.genes.reduce((acc, g) => acc + g.percent, 0);
  assert.equal(sum, 100);
  assert.equal(dna.genotype.length, 4);
  assert.ok(dna.synthesizedRules.includes('TASTE:DNA:'));
  assert.ok(dna.synthesizedRules.includes('pytest -q'));
});

test('gallery studio shares the editorial surfaces of the CLI and API', () => {
  const fs = require('node:fs');
  const vm = require('node:vm');
  const { fonts, palette } = require('../src/almanac-tokens');
  const context = {
    window: {}, document: { documentElement: {} },
    getComputedStyle: () => ({ getPropertyValue: name => name.startsWith('--font-')
      ? fonts[name.slice(7)] : palette[name.slice(2)] }),
  };
  vm.runInNewContext(fs.readFileSync(require.resolve('../docs/gallery-plates.js'), 'utf8'), context);
  const { dna, tax, card, badge } = context.window.GalleryPlates;
  const specimen = dna({ author: 'sample', genes: [52, 25, 23].map(percent => ({ name: 'sample', percent })) });
  const receipt = tax({ items: [], totalAnnualUsd: 3.5 }, () => '');
  const dossier = card('sample', 'one', 'two', 'Minimalist', 96);
  const micro = badge('taste', '96/100');
  for (const svg of [specimen, receipt, dossier, micro]) {
    assert.match(svg, /lining-nums tabular-nums/);
    assert.doesNotMatch(svg, /ex[- ]libris|reticle|Gradient/i);
  }
  assert.match(specimen, /rx="2" fill="#faf9f5" stroke="#ddd9d0"/);
  assert.deepEqual(Array.from(specimen.matchAll(/<line[^>]+stroke="([^"]+)" stroke-width="1.5"/g), match => match[1]),
    ['#2470c4', '#cf6b5b', '#5c4c69']);
  assert.match(specimen, /fill="#181619"[^>]*>52%<\/text>/);
  assert.match(receipt, /rx="2" fill="#faf9f5" stroke="#ddd9d0"/);
  assert.match(receipt, /fill="#faf0ed" stroke="#b54b3c"/);
  assert.match(receipt, /fill="none" stroke="#b54b3c"/);
  assert.match(receipt, /fill="#b54b3c"[^>]*>\$3\.50\/YR/);
  const free = tax({ items: [], totalAnnualUsd: 0, taxFree: true }, () => '');
  assert.match(free, /fill="#faf0ed" stroke="#b54b3c"/);
  assert.match(free, /TAX-EXEMPT/);
  assert.match(dossier, /fill="#f1eef4" stroke="#ddd9d0"/);
  assert.match(dossier, /stroke="#2470c4" stroke-width="4"/);
  assert.match(micro, /rx="2" fill="#eaf1f8"/);
  assert.match(micro, /fill="#181619"[^>]*>96\/100/);
});


test('Page keeps the slot palette, focusable rules and bounded motion in its sources', () => {
  const fs = require('node:fs');
  const read = file => fs.readFileSync(require.resolve(`../docs/${file}`), 'utf8');
  const html = read('index.html');
  const css = read('gallery-almanac.css');
  const js = read('gallery.js');
  assert.equal((html.match(/class="tab-btn"/g) ?? []).length, 7);
  assert.match(html, /<dialog id="rule-preview-modal"[^>]*aria-labelledby/);
  assert.match(html, /id="modal-rule-content"[^>]*tabindex="0"/);
  assert.match(js, /addEventListener\('cancel'/);
  assert.match(js, /selection !== previewSelection/);
  assert.match(css, /\.gallery-search \{ display: grid/);
  assert.match(css, /\.project-title \{ color: var\(--accent-cobalt\); font: 500/);
  assert.match(css, /\.project-archetype, \.revision-chip \{\s+background: var\(--bg-plate-plum\); color: var\(--accent-plum\)/);
  assert.match(css, /\.style-filter\[aria-pressed="true"\] \{ background: var\(--accent-cobalt\)/);
  assert.match(css, /font-variant-numeric: lining-nums tabular-nums/);
  assert.match(css, /@media \(hover: hover\) and \(pointer: fine\)/);
  assert.match(css, /@media \(prefers-reduced-motion: reduce\)/);
  assert.match(css, /@media print \{[\s\S]+--bg-page: #ffffff/);
  for (const source of [css, html, js, read('gallery-plates.js')]) {
    assert.doesNotMatch(source, /#(?:141b34|4f6b9b|8b2635|14171f|eef2f8|e8edf5|dddad0)\b|transition:\s*all\b|scale\(0\)/i);
  }
});

test('archived Markdown builds semantic nodes, not HTML, and keeps links and images inert by default', () => {
  const { render } = require('../docs/rule-markdown');
  const make = tag => ({
    tag, children: [], attrs: {}, content: '',
    append(child) { this.children.push(child); },
    setAttribute(name, value) { this.attrs[name] = String(value); },
    set textContent(value) { this.content = value; },
    get textContent() { return this.content + this.children.map(child => child.textContent).join(''); },
  });
  const doc = {
    createElement: make,
    createDocumentFragment: () => make('#fragment'),
    createTextNode: text => { const n = make('#text'); n.textContent = text; return n; },
  };
  const rawUrl = 'https://raw.githubusercontent.com/joe1chief/taste-your-taste/01234567/curated/example/AGENTS.md';
  const content = [
    '# Rules', '', '**Required** and *recommended*.', '', '3. Install', '4. Verify',
    '', '> Never apply an unreviewed change.', '', '| Item | Policy |', '| --- | --- |', '| Tests | `npm test` |',
    '', '```sh', 'echo "raw"', '```', '',
    '[Related notes](./NOTES.md#run)',
    '[Reference](https://example.com/reference)',
    '[Unencrypted](http://example.com/reference)',
    '[Scheme-relative](//example.com/reference)',
    '[Credentials](https://name@example.com/reference)',
    '', '![Diagram](https://example.com/image.png)',
    '', '<aside style="color:red">Raw HTML remains literal.</aside>',
  ].join('\n');
  const tree = render(doc, content, rawUrl);
  const flatten = node => [node, ...node.children.flatMap(flatten)];
  const all = flatten(tree);
  const tags = new Set(all.map(n => n.tag));
  for (const tag of ['h1', 'strong', 'em', 'ol', 'li', 'blockquote', 'table', 'th', 'td', 'pre', 'code']) assert.ok(tags.has(tag), tag);
  assert.equal(all.find(n => n.tag === 'ol').attrs.start, '3');
  assert.equal(all.find(n => n.tag === 'pre').textContent, 'echo "raw"\n');
  assert.ok(!tags.has('img') && !tags.has('aside'));
  assert.match(tree.textContent, /\[Image: Diagram\]/);
  assert.ok(tree.textContent.includes('<aside style="color:red">'));
  const links = all.filter(n => n.tag === 'a');
  assert.deepEqual(links.map(n => n.attrs.href), [
    'https://github.com/joe1chief/taste-your-taste/blob/01234567/curated/example/NOTES.md#run',
    'https://example.com/reference',
  ]);
  assert.ok(links.every(n => n.attrs.rel === 'noopener noreferrer'));
  assert.equal(render(doc, 'x'.repeat(128 * 1024 + 1), rawUrl), null);
  assert.equal(render(doc, Array.from({ length: 3100 }, () => '**x**').join('\n\n'), rawUrl), null);
});
