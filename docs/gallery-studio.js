    let toastTimer = null;
    let latestDnaProfile = null;

    function showToast(msg) {
      const el = document.getElementById('global-toast');
      if (!el) return;
      el.textContent = `✔ ${msg}`;
      el.classList.remove('opacity-0');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => el.classList.add('opacity-0'), 2200);
    }

    function copyCmdText(cmd) {
      navigator.clipboard.writeText(cmd);
      showToast(`Copied: ${cmd}`);
    }

    function escapeXmlText(val) {
      return String(val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function switchTab(rawId) {
      const tabId = rawId === 'pruner' ? 'tax' : rawId;
      document.querySelectorAll('.tab-view').forEach(el => el.classList.add('hidden'));
      document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.setAttribute('aria-pressed', String(btn.id === `tab-${tabId}`));
      });
      document.getElementById(`view-${tabId}`)?.classList.remove('hidden');
    }

    function downloadSvgFromContainer(containerId, filename) {
      const container = document.getElementById(containerId);
      const svgEl = container ? container.querySelector('svg') : null;
      if (!svgEl) return;
      const blob = new Blob([svgEl.outerHTML], { type: 'image/svg+xml;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast(`Downloaded ${filename}`);
    }

    const STUDIO_THEMES = {
      cyber: { primary: '#f43f5e', secondary: '#8b5cf6', accent: '#22d3ee', bg0: '#05070e', bg1: '#0a0f1d', bg2: '#060913', chrome: '#080c17', panel: '#0c1324' },
      matrix: { primary: '#10b981', secondary: '#059669', accent: '#34d399', bg0: '#030906', bg1: '#07150e', bg2: '#040c08', chrome: '#05100a', panel: '#091c13' },
      midnight: { primary: '#38bdf8', secondary: '#6366f1', accent: '#a855f7', bg0: '#040814', bg1: '#0a1328', bg2: '#060b18', chrome: '#070e1e', panel: '#0d1832' },
      sunset: { primary: '#f59e0b', secondary: '#f97316', accent: '#fb7185', bg0: '#0c0704', bg1: '#190f07', bg2: '#100904', chrome: '#120a05', panel: '#1f130a' },
      noir: { primary: '#f1f5f9', secondary: '#94a3b8', accent: '#38bdf8', bg0: '#050507', bg1: '#0f1014', bg2: '#08080b', chrome: '#0a0a0e', panel: '#14151b' },
      dracula: { primary: '#ff79c6', secondary: '#bd93f9', accent: '#8be9fd', bg0: '#0b0914', bg1: '#161224', bg2: '#0e0b18', chrome: '#110e1d', panel: '#1d1830' },
      tron: { primary: '#00f0ff', secondary: '#0284c7', accent: '#f97316', bg0: '#02080d', bg1: '#05131f', bg2: '#030b12', chrome: '#040e17', panel: '#081b2b' },
    };

    const STUDIO_ARCHETYPE_MAP = {
      'Defensive Architect': { color: '#10b981', bg: 'rgba(16, 185, 129, 0.11)', border: 'rgba(16, 185, 129, 0.45)', iconPath: 'M7 1L12.5 3.5V7.5C12.5 10.8 10.1 13.4 7 14.5C3.9 13.4 1.5 10.8 1.5 7.5V3.5L7 1ZM5.2 7.6L6.6 9L9.4 5.8' },
      'Anti-Slop Minimalist': { color: '#38bdf8', bg: 'rgba(56, 189, 248, 0.11)', border: 'rgba(56, 189, 248, 0.45)', iconPath: 'M7 1L13 7L7 13L1 7L7 1ZM7 4.2L4.2 7L7 9.8L9.8 7L7 4.2Z' },
      'Hacker Velocity': { color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.11)', border: 'rgba(245, 158, 11, 0.45)', iconPath: 'M8.2 1L2.5 8H7L5.8 13.8L11.8 6.6H7.3L8.2 1Z' },
      'Engineering Craft': { color: '#c084fc', bg: 'rgba(192, 132, 252, 0.11)', border: 'rgba(192, 132, 252, 0.45)', iconPath: 'M7 1.5L12 4.4V10.1L7 13L2 10.1V4.4L7 1.5ZM7 5.2A2.1 2.1 0 1 0 7 9.4A2.1 2.1 0 1 0 7 5.2Z' },
      'Pragmatic Systems': { color: '#22d3ee', bg: 'rgba(34, 211, 238, 0.11)', border: 'rgba(34, 211, 238, 0.45)', iconPath: 'M2 3H12V6H2V3ZM2 8.5H12V11.5H2V8.5ZM4 4.5H5M4 10H5' },
    };

    function computeHexSigClient(input) {
      let hash = 0x811c9dc5;
      const str = String(input || 'taste');
      for (let i = 0; i < str.length; i++) {
        hash ^= str.charCodeAt(i);
        hash = Math.imul(hash, 0x01000193) >>> 0;
      }
      return (hash & 0xffffff).toString(16).toUpperCase().padStart(6, '0');
    }

    // ==================== CODE DNA STUDIO ====================
    function renderDnaCardClientSvg(profile, themeKey) {
      if (themeKey === 'almanac') return GalleryPlates.dna(profile);
      const th = STUDIO_THEMES[themeKey] || STUDIO_THEMES.cyber;
      const author = escapeXmlText(profile.author || 'developer');
      const repoName = escapeXmlText(profile.repoName || 'workspace');
      const genotype = escapeXmlText(profile.genotype || 'STPZ');
      const mbtiTitle = escapeXmlText(profile.mbtiTitle || 'INTJ-A // Surgical Purist');
      const genes = profile.genes;
      const sig = computeHexSigClient(`${author}:${genotype}:${genes.map(g => g.id + g.percent).join('-')}`);

      const totalBarW = 496;
      const w0 = Math.max(24, Math.round((genes[0].percent / 100) * totalBarW));
      const w1 = Math.max(18, Math.round((genes[1].percent / 100) * totalBarW));
      const w2 = Math.max(12, totalBarW - w0 - w1);
      const depsLabel = profile.deps === 0 ? '0 (STDLIB)' : String(profile.deps);

      const rows = genes.map((g, idx) => {
        const ry = idx * 30;
        const fillW = Math.max(8, Math.round((g.percent / 100) * 150));
        return `<g transform="translate(0, ${ry})">
          <circle cx="6" cy="9" r="4.5" fill="${g.color}"/>
          <text x="18" y="13" font-family="JetBrains Mono, monospace" font-size="11.5" font-weight="800" fill="#f8fafc">${String(g.percent).padStart(2, ' ')}%</text>
          <text x="54" y="13" font-family="Inter, sans-serif" font-size="12" font-weight="700" fill="${g.color}">${escapeXmlText(g.name)}</text>
          <text x="128" y="13" font-family="JetBrains Mono, monospace" font-size="10.5" fill="#94a3b8">${escapeXmlText(g.tagline)}</text>
          <rect x="336" y="4" width="160" height="9" rx="4.5" fill="#131c2e"/>
          <rect x="336" y="4" width="${fillW}" height="9" rx="4.5" fill="${g.color}"/>
        </g>`;
      }).join('');

      return `<svg xmlns="http://www.w3.org/2000/svg" width="540" height="310" viewBox="0 0 540 310" fill="none">
        <defs>
          <clipPath id="cDnaClip"><rect x="0.5" y="0.5" width="539" height="309" rx="14"/></clipPath>
          <linearGradient id="cDnaBg" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="${th.bg0}"/><stop offset="55%" stop-color="${th.bg1}"/><stop offset="100%" stop-color="${th.bg2}"/>
          </linearGradient>
          <linearGradient id="cDnaRim" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="${th.primary}" stop-opacity="0.9"/>
            <stop offset="50%" stop-color="${th.secondary}" stop-opacity="0.4"/>
            <stop offset="100%" stop-color="${th.accent}" stop-opacity="0.9"/>
          </linearGradient>
        </defs>
        <g clip-path="url(#cDnaClip)">
          <rect width="540" height="310" fill="url(#cDnaBg)"/>
          <rect width="540" height="34" fill="${th.chrome}" fill-opacity="0.92"/>
          <line x1="0" y1="34" x2="540" y2="34" stroke="#1e293b"/>
          <rect y="280" width="540" height="30" fill="${th.chrome}" fill-opacity="0.94"/>
          <line x1="0" y1="280" x2="540" y2="280" stroke="#1e293b"/>
        </g>
        <rect x="0.6" y="0.6" width="538.8" height="308.8" rx="14" stroke="url(#cDnaRim)" stroke-width="1.2"/>
        <g transform="translate(16, 11)">
          <circle cx="5" cy="6" r="4" fill="#ff5f56" fill-opacity="0.85"/>
          <circle cx="17" cy="6" r="4" fill="#ffbd2e" fill-opacity="0.85"/>
          <circle cx="29" cy="6" r="4" fill="#27c93f" fill-opacity="0.85"/>
          <text x="50" y="10" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700" fill="#94a3b8">~/dna-sequencer/<tspan fill="#f8fafc">@${author}</tspan><tspan fill="#64748b"> (${repoName})</tspan></text>
          <text x="508" y="10" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="${th.accent}">GENOME:0x${sig}</text>
        </g>
        <g transform="translate(22, 48)">
          <rect width="496" height="48" rx="8" fill="${th.panel}" stroke="${th.primary}" stroke-opacity="0.45"/>
          <rect x="10" y="9" width="68" height="30" rx="5" fill="${th.primary}" fill-opacity="0.18" stroke="${th.primary}"/>
          <text x="44" y="29" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="15" font-weight="800" fill="${th.primary}" letter-spacing="1.5">${genotype}</text>
          <text x="90" y="23" font-family="Inter, sans-serif" font-size="13" font-weight="800" fill="#f8fafc">${mbtiTitle}</text>
          <text x="90" y="39" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="600" fill="#94a3b8">${escapeXmlText(profile.chronotype)}</text>
        </g>
        <g transform="translate(22, 108)">
          <text x="0" y="9" font-family="JetBrains Mono, monospace" font-size="8.5" font-weight="700" fill="${th.primary}" letter-spacing="1.1">01 // MASTER DEVELOPER SIMILARITY SPECTRUM</text>
          <g transform="translate(0, 16)">
            <rect x="0" y="0" width="${w0}" height="12" rx="3" fill="${genes[0].color}"/>
            <rect x="${w0 + 2}" y="0" width="${Math.max(4, w1 - 2)}" height="12" rx="3" fill="${genes[1].color}"/>
            <rect x="${w0 + w1 + 2}" y="0" width="${Math.max(4, w2 - 2)}" height="12" rx="3" fill="${genes[2].color}"/>
          </g>
        </g>
        <g transform="translate(22, 146)">${rows}</g>
        <g transform="translate(22, 242)">
          <rect x="0" y="0" width="118" height="26" rx="5" fill="#0b1120" stroke="#1e293b"/>
          <text x="59" y="16.5" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="#cbd5e1">COMMITS: <tspan fill="${th.accent}">${profile.commits}</tspan></text>
          <rect x="126" y="0" width="124" height="26" rx="5" fill="#0b1120" stroke="#1e293b"/>
          <text x="188" y="16.5" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="#cbd5e1">DEPS: <tspan fill="#10b981">${escapeXmlText(depsLabel)}</tspan></text>
          <rect x="258" y="0" width="118" height="26" rx="5" fill="#0b1120" stroke="#1e293b"/>
          <text x="317" y="16.5" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="#cbd5e1">FN LOC: <tspan fill="#f59e0b">~${profile.fnLoc}</tspan></text>
          <rect x="384" y="0" width="112" height="26" rx="5" fill="#0b1120" stroke="#1e293b"/>
          <text x="440" y="16.5" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="#cbd5e1">TESTS: <tspan fill="#c084fc">${profile.testPct}%</tspan></text>
        </g>
        <g transform="translate(18, 299)">
          <text x="0" y="0" font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="700" fill="${th.primary}">❯</text>
          <text x="12" y="0" font-family="JetBrains Mono, monospace" font-size="10" font-weight="600" fill="#cbd5e1">npx taste-code dna --write</text>
          <text x="504" y="0" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="9" font-weight="800" fill="${th.primary}" letter-spacing="1.2">CODE GENOME WRAPPED</text>
        </g>
      </svg>`;
    }

    function loadDnaPreset(kind) {
      if (kind === 'karpathy') {
        document.getElementById('dna-repo').value = 'min-gpt-c';
        document.getElementById('dna-lang').value = 'Python';
        document.getElementById('dna-deps').value = '0';
        document.getElementById('dna-fnloc').value = '18';
        document.getElementById('dna-depth').value = '1';
        document.getElementById('dna-tests').value = '16';
        document.getElementById('dna-strict').checked = false;
        document.getElementById('dna-defensive').checked = false;
        document.getElementById('dna-gitlog').value = 'a19f20c train loop in 140 lines\nb82d11e remove wrapper class\nc40a991 pure tensor forward pass\n91ef02b 02:15 midnightattention tweak';
      } else if (kind === 'antfu') {
        document.getElementById('dna-repo').value = 'ts-starter';
        document.getElementById('dna-lang').value = 'TypeScript';
        document.getElementById('dna-deps').value = '2';
        document.getElementById('dna-fnloc').value = '20';
        document.getElementById('dna-depth').value = '2';
        document.getElementById('dna-tests').value = '34';
        document.getElementById('dna-strict').checked = true;
        document.getElementById('dna-defensive').checked = false;
        document.getElementById('dna-gitlog').value = 'f12a901 feat: strict generic inference\ne08b112 refactor: zero-any config\nd77c320 test: add vitest edge snapshots\nc19f004 chore: release v2.1.0';
      } else if (kind === 'goblin') {
        document.getElementById('dna-repo').value = 'weekend-ship';
        document.getElementById('dna-lang').value = 'JavaScript';
        document.getElementById('dna-deps').value = '1';
        document.getElementById('dna-fnloc').value = '26';
        document.getElementById('dna-depth').value = '2';
        document.getElementById('dna-tests').value = '8';
        document.getElementById('dna-strict').checked = false;
        document.getElementById('dna-defensive').checked = false;
        document.getElementById('dna-gitlog').value = '71ab90c 02:41 ship it\n62cd118 03:12 hotfix prod\n55ef091 01:55 wip fast stream\n44aa002 23:48 launch landing';
      } else if (kind === 'linus') {
        document.getElementById('dna-repo').value = 'zero-copy-io';
        document.getElementById('dna-lang').value = 'Rust';
        document.getElementById('dna-deps').value = '0';
        document.getElementById('dna-fnloc').value = '22';
        document.getElementById('dna-depth').value = '2';
        document.getElementById('dna-tests').value = '30';
        document.getElementById('dna-strict').checked = true;
        document.getElementById('dna-defensive').checked = true;
        document.getElementById('dna-gitlog').value = '99ac120 fix: enforce ring-buffer invariant\n88bd210 perf: remove heap allocation\n77ce300 test: fuzz boundary offsets';
      }
      runClientDna();
    }

    function runClientDna() {
      if (typeof window.computeDnaClient !== 'function') return;
      const theme = document.getElementById('dna-theme')?.value || 'almanac';
      const profile = window.computeDnaClient({
        user: document.getElementById('dna-user')?.value || 'developer',
        repo: document.getElementById('dna-repo')?.value || 'my-project',
        language: document.getElementById('dna-lang')?.value || 'Python',
        deps: Number(document.getElementById('dna-deps')?.value || 0),
        fnLoc: Number(document.getElementById('dna-fnloc')?.value || 20),
        depth: Number(document.getElementById('dna-depth')?.value || 2),
        testPct: Number(document.getElementById('dna-tests')?.value || 22),
        strictTypes: Boolean(document.getElementById('dna-strict')?.checked),
        defensive: Boolean(document.getElementById('dna-defensive')?.checked),
        gitLog: document.getElementById('dna-gitlog')?.value || '',
      });
      latestDnaProfile = profile;
      const svgBox = document.getElementById('dna-svg-container');
      if (svgBox) svgBox.innerHTML = renderDnaCardClientSvg(profile, theme);
      const rulesOut = document.getElementById('dna-rules-output');
      if (rulesOut) rulesOut.textContent = profile.synthesizedRules;
    }

    function copyDnaRules() {
      if (!latestDnaProfile) return;
      navigator.clipboard.writeText(latestDnaProfile.synthesizedRules);
      showToast('Personal CLAUDE.md copied to clipboard!');
    }

    function copyDnaEmbed() {
      if (!latestDnaProfile) return;
      const theme = document.getElementById('dna-theme')?.value || 'almanac';
      const g = latestDnaProfile.genes;
      const params = new URLSearchParams({
        user: latestDnaProfile.author,
        repo: latestDnaProfile.repoName,
        genotype: latestDnaProfile.genotype,
        g1: g[0].id,
        p1: String(g[0].percent),
        g2: g[1].id,
        p2: String(g[1].percent),
        g3: g[2].id,
        theme,
      });
      const md = `[![My Code DNA](https://taste-your-taste.vercel.app/api/dna?${params.toString()})](https://github.com/joe1chief/taste-your-taste)`;
      navigator.clipboard.writeText(md);
      showToast('Code DNA Markdown embed copied!');
    }

    // ==================== SLOP TAX RECEIPT STUDIO ====================
    function buildReceiptZigZag(x, yTop, width, height, teeth, toothH) {
      const step = width / teeth;
      const pts = [];
      for (let i = 0; i <= teeth; i++) {
        pts.push(`${(x + i * step).toFixed(1)},${i % 2 === 0 ? yTop : yTop + toothH}`);
      }
      const yBot = yTop + height;
      for (let i = teeth; i >= 0; i--) {
        pts.push(`${(x + i * step).toFixed(1)},${i % 2 === 0 ? yBot : yBot - toothH}`);
      }
      return pts.join(' ');
    }

    function buildReceiptBarcode(xStart, y, totalW, h, seed, color) {
      const widths = [2.5, 1.2, 3.4, 1.2, 1.8, 2.8, 1.2, 1.5];
      let cursor = xStart;
      let idx = 0;
      let out = '';
      while (cursor < xStart + totalW - 4) {
        const code = seed.charCodeAt(idx % seed.length) || 65;
        const w = widths[(code + idx) % widths.length];
        const gap = 1.6 + ((code + idx * 3) % 3) * 0.9;
        if (cursor + w <= xStart + totalW) {
          out += `<rect x="${cursor.toFixed(1)}" y="${y}" width="${w.toFixed(1)}" height="${h}" fill="${color}"/>`;
        }
        cursor += w + gap;
        idx++;
      }
      return out;
    }

    function renderTaxReceiptClientSvg(report, rawTheme) {
      if (rawTheme === 'almanac') return GalleryPlates.tax(report, buildReceiptBarcode);
      const isPaper = rawTheme === 'paper';
      const th = STUDIO_THEMES[rawTheme] || STUDIO_THEMES.cyber;
      const receiptNo = computeHexSigClient(`${report.targetName}:${report.totalAnnualUsd}:${report.totalWastedTokens}:${report.turnsPerDay}`);
      const displayItems = report.items && report.items.length > 0
        ? report.items
        : [{ code: 'TAX-00', label: 'CONVERSATIONAL SLOP', hint: 'zero polite filler detected', count: 0, wastedTokens: 0, annualUsd: 0 }];

      const W = 440;
      const rowH = 38;
      const paperH = 364 + displayItems.length * rowH;
      const H = paperH + 36;

      const voidBg = isPaper ? '#0f172a' : th.bg0;
      const paperFill = isPaper ? '#f7f6ef' : th.bg1;
      const inkMain = isPaper ? '#111827' : '#f8fafc';
      const inkMuted = isPaper ? '#52525b' : '#94a3b8';
      const inkDim = isPaper ? '#a1a1aa' : '#334155';
      const accentPrimary = report.taxFree ? '#10b981' : (isPaper ? '#dc2626' : th.primary);
      const accentSecondary = isPaper ? '#1d4ed8' : th.accent;
      const totalBoxBg = report.taxFree ? 'rgba(16, 185, 129, 0.14)' : (isPaper ? 'rgba(220, 38, 38, 0.09)' : 'rgba(244, 63, 94, 0.14)');

      const poly = buildReceiptZigZag(22, 18, W - 44, paperH, 24, 7);
      let cy = 148;
      const rowsSvg = displayItems.map(it => {
        const y = cy;
        cy += rowH;
        const qty = `${String(it.count).padStart(2, '0')}x`;
        const usd = `$${Number(it.annualUsd).toFixed(2)}`;
        return `<g transform="translate(44, ${y})">
          <text x="0" y="13" font-family="JetBrains Mono, monospace" font-size="11" font-weight="800" fill="${accentPrimary}">${qty}</text>
          <text x="32" y="13" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700" fill="${inkMain}">${escapeXmlText(it.label)}</text>
          <text x="352" y="13" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="11.5" font-weight="800" fill="${inkMain}">${usd}</text>
          <text x="32" y="27" font-family="JetBrains Mono, monospace" font-size="9" fill="${inkMuted}">${escapeXmlText(it.hint)} (~${it.wastedTokens} tok/turn)</text>
        </g>`;
      }).join('');

      const sumY = cy + 10;
      const totalUsdStr = `$${Number(report.totalAnnualUsd).toFixed(2)}`;
      const coffeeLine = report.taxFree
        ? '0 CUPS WASTED // CERTIFIED TAX-EXEMPT'
        : `ENOUGH FOR ${report.icedAmericanos} ICED AMERICANOS ($5/CUP)`;
      const stampText = report.taxFree
        ? 'ZERO SLOP // CHEF CERTIFIED'
        : 'EVADE TAX: npx taste-code prune -w';
      const teamSuffix = report.teamSize > 1 ? ` x ${report.teamSize} DEVS` : '';
      const billingMeta = `${report.turnsPerDay} TURNS/DAY x ${report.stepsPerTurn} STEPS${teamSuffix} (${String(report.modelId).toUpperCase()})`;

      return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" fill="none">
        <rect width="${W}" height="${H}" rx="16" fill="${voidBg}"/>
        <polygon points="${poly}" fill="${paperFill}" stroke="${isPaper ? '#d4d4d8' : accentPrimary}" stroke-opacity="${isPaper ? '0.8' : '0.45'}" stroke-width="1.2"/>
        <g transform="translate(220, 52)">
          <text x="0" y="0" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="13.5" font-weight="800" fill="${inkMain}" letter-spacing="1.2">AI SLOP TAX RECEIPT</text>
          <text x="0" y="17" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="600" fill="${inkMuted}">BUREAU OF CONTEXT WINDOW ECONOMICS</text>
          <text x="0" y="33" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9" fill="${accentSecondary}">FILE: CLAUDE.md  •  #TX-${receiptNo}</text>
          <text x="0" y="47" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="8.5" fill="${inkMuted}">${escapeXmlText(billingMeta)}</text>
        </g>
        <line x1="42" y1="112" x2="398" y2="112" stroke="${inkDim}" stroke-width="1.2" stroke-dasharray="4 3"/>
        <text x="44" y="128" font-family="JetBrains Mono, monospace" font-size="9" font-weight="700" fill="${inkMuted}">QTY  TAXABLE PROMPT OFFENSE</text>
        <text x="396" y="128" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="9" font-weight="700" fill="${inkMuted}">USD / YR</text>
        <line x1="42" y1="136" x2="398" y2="136" stroke="${inkDim}" stroke-width="1" stroke-dasharray="2 3"/>
        ${rowsSvg}
        <g transform="translate(42, ${sumY})">
          <line x1="0" y1="0" x2="356" y2="0" stroke="${inkDim}" stroke-width="1.2" stroke-dasharray="4 3"/>
          <text x="2" y="19" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="600" fill="${inkMuted}">PROMPT CONTEXT OVERHEAD</text>
          <text x="354" y="19" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="${inkMain}">${report.totalWastedTokens} / ${report.originalTokens} TOK (${report.wastePercent}%)</text>
          <text x="2" y="35" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="600" fill="${inkMuted}">ANNUAL CONTEXT INJECTIONS</text>
          <text x="354" y="35" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="${inkMain}">${report.annualInjections.toLocaleString('en-US')}x / YR</text>
          <rect x="0" y="48" width="356" height="58" rx="7" fill="${totalBoxBg}" stroke="${accentPrimary}" stroke-width="1.5"/>
          <text x="14" y="71" font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="800" fill="${accentPrimary}">ANNUAL SLOP TAX</text>
          <text x="342" y="75" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="22" font-weight="800" fill="${accentPrimary}">${totalUsdStr}<tspan font-size="10.5">/YR</tspan></text>
          <text x="14" y="94" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="${inkMain}">${escapeXmlText(coffeeLine)}</text>
          <rect x="0" y="118" width="356" height="26" rx="5" fill="${isPaper ? '#18181b' : th.panel}" stroke="${accentSecondary}" stroke-opacity="0.55"/>
          <text x="178" y="135" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="${isPaper ? '#f8fafc' : accentSecondary}">${escapeXmlText(stampText)}</text>
          <g transform="translate(28, 156)">
            ${buildReceiptBarcode(0, 0, 300, 30, receiptNo + String(report.totalWastedTokens), isPaper ? '#18181b' : '#cbd5e1')}
            <text x="150" y="42" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="8.5" letter-spacing="2" fill="${inkMuted}">TASTE-YOUR-TASTE // ${receiptNo}</text>
          </g>
        </g>
      </svg>`;
    }

    function loadTaxSample() {
      const tick = String.fromCharCode(96);
      document.getElementById('tax-input').value = [
        '# Project Agent Guidelines',
        'You are a world-class expert software assistant. Here are the project guidelines:',
        'Please be very helpful, polite, and friendly to every developer.',
        'Please always write clean, readable code and follow all industry best practices.',
        'We strive for excellence and we value collaboration and empathy.',
        'As an AI assistant, if you make a mistake, kindly apologize immediately.',
        'Feel free to ask clarifying questions whenever possible.',
        '',
        '## Engineering Rules',
        `- Please run ${tick}npm test${tick} and ${tick}eslint --fix${tick} before concluding any task.`,
        `- Kindly ensure that you never introduce ${tick}any${tick} types or external runtime dependencies.`,
        '- Deliver minimal surgical diffs without restating unchanged code.',
        '',
        'Thank you in advance! Thanks!',
      ].join('\n');
      runClientTax();
    }

    function runClientTax() {
      if (typeof window.calculateSlopTaxClient !== 'function') return;
      const raw = document.getElementById('tax-input')?.value || '';
      const turnsPerDay = Number(document.getElementById('tax-turns')?.value || 150);
      const model = document.getElementById('tax-model')?.value || 'opus';
      const teamSize = Number(document.getElementById('tax-devs')?.value || 1);
      const theme = document.getElementById('tax-theme')?.value || 'almanac';

      const report = window.calculateSlopTaxClient(raw, { turnsPerDay, model, teamSize });
      const svgBox = document.getElementById('tax-svg-container');
      if (svgBox) svgBox.innerHTML = renderTaxReceiptClientSvg(report, theme);
      const prunedEl = document.getElementById('tax-pruned-output');
      if (prunedEl) prunedEl.textContent = report.prunedContent || '(Paste instructions above to preview distilled tax-free contract)';
    }

    function evadeSlopTaxNow() {
      const pruned = document.getElementById('tax-pruned-output')?.textContent || '';
      if (!pruned || pruned.startsWith('(')) return;
      document.getElementById('tax-input').value = pruned;
      runClientTax();
      showToast('Slop Tax evaded! Annual waste is now $0.00/yr.');
    }

    function copyTaxPrunedOutput() {
      const text = document.getElementById('tax-pruned-output')?.textContent || '';
      if (!text) return;
      navigator.clipboard.writeText(text);
      showToast('Copied tax-free prompt!');
    }

    // ==================== BLENDER, ROAST & BADGE STUDIO ====================
    function updateBlendCommand() {
      const style = document.getElementById('blend-style').value;
      const tone = document.getElementById('blend-tone').value;
      const target = document.getElementById('blend-target').value;

      let cmd = `npx taste-code blend --style ${style} --tone ${tone}`;
      if (target !== 'claude') {
        cmd += ` --target ${target}`;
      }
      document.getElementById('blend-cmd-output').textContent = cmd;

      const descMap = {
        antfu: 'Strict TypeScript hygiene, zero-any policy, and modern ESM configuration.',
        karpathy: 'Radical simplicity, raw single-file execution, and zero unnecessary dependencies.',
        stripe: 'Defensive API contracts, explicit HTTP boundaries, and robust idempotency.',
        minimalist: 'Zero-dependency philosophy, vanilla primitives, and zero bloat.',
        defensive: 'Strict boundary assertions, invariant verification, and static checking.',
        hacker: 'Rapid execution, 160-char lines, and thin wrapper patterns.'
      };

      const toneMap = {
        karpathy: 'Diff-first, outcome-driven responses with zero conversational filler.',
        linus: 'Brutally honest, zero fluff, intolerant of over-engineered boilerplate.',
        terse: 'Ultra-compact code-only responses with fewer than 5 lines of commentary.',
        teacher: 'Pedagogical Socratic dialogue explaining invariant trade-offs.'
      };

      document.getElementById('blend-description').innerHTML = `
        <div class="font-semibold text-ink mb-1">Hybrid Personality:</div>
        <div>Combining <strong class="text-navy">${descMap[style]}</strong> with <strong class="text-navy">${toneMap[tone]}</strong></div>
      `;
    }

    function copyBlendCommand() {
      const text = document.getElementById('blend-cmd-output').textContent;
      navigator.clipboard.writeText(text);
      showToast(`Copied: ${text}`);
    }

    function loadSample(type) {
      if (type === 'slop') {
        document.getElementById('roast-input').value = '# General Rules\nPlease be helpful, polite, and friendly to the user.\nAlways write clean, readable code and follow all industry best practices.\nWe strive for excellence. If you make a mistake, apologize immediately.\nThank you!';
      } else {
        document.getElementById('roast-input').value = '# Repository Operational Contract\n- Test command: pytest -v tests/\n- Formatter: ruff check --fix\n- Zero fluff. Never apologize, never say "Certainly!".\n- Deliver git patch immediately.\n- Do not add third-party packages for utilities under 20 lines.';
      }
    }

    function runRoast() {
      const text = document.getElementById('roast-input').value.trim();
      if (!text) {
        showToast('Paste agent instructions first.');
        return;
      }

      let score = 85;
      const sins = [];

      const politeHits = text.match(/\b(please|thank you|thanks|kindly|sorry|apologize)\b/gi) || [];
      if (politeHits.length > 0) {
        score -= Math.min(30, politeHits.length * 10);
        sins.push(`Slop Tax Offense: Found ${politeHits.length} polite/apologetic words wasting context dollars.`);
      }

      if (/clean code|best practice|strive for excellence/i.test(text)) {
        score -= 25;
        sins.push("Platitude Sin: 'Clean code' and 'best practices' are unmeasurable corporate fluff.");
      }

      if (/be helpful|friendly/i.test(text)) {
        score -= 20;
        sins.push("Ambiguity Sin: 'Be helpful' is a vague vibe, not an operational constraint.");
      }

      if (!/\b(never|do not|don't|must not|forbid|prohibit)\b/i.test(text)) {
        score -= 20;
        sins.push('Zero Negative Armor: No explicit forbidden boundaries (never / do not).');
      } else {
        score += 8;
      }

      if (!/\b(pytest|npm|pnpm|cargo|go test|ruff|eslint|vitest|make|just|gradle)\b/i.test(text)) {
        score -= 15;
        sins.push('Zero Verification: No executable test or lint runner command provided.');
      } else {
        score += 7;
      }

      score = Math.max(5, Math.min(99, score));

      let verdict = "SPECIFIC AND TESTABLE";
      let quote = "The rules are concise and include concrete checks.";

      if (score < 40) {
        verdict = 'MISSING KEY CHECKS';
        quote = '"Replace generic guidance with explicit constraints and a test command."';
      } else if (score < 70) {
        verdict = 'NEEDS MORE SPECIFICITY';
        quote = '"Keep actionable instructions and remove repeated or non-operational wording."';
      } else if (score < 88) {
        verdict = 'MOSTLY SPECIFIC';
        quote = '"Clarify any remaining prohibitions and check for repeated instructions."';
      }

      document.getElementById('roast-score-badge').textContent = `SCORE: ${score}/100`;
      document.getElementById('roast-verdict').textContent = verdict;
      document.getElementById('roast-quote').textContent = quote;

      const sinsList = document.getElementById('roast-sins');
      sinsList.replaceChildren();
      if (sins.length === 0) {
        const ok = document.createElement('li');
        ok.className = 'text-navy';
        ok.textContent = 'No audit flags detected by the local checks.';
        sinsList.appendChild(ok);
      } else {
        sins.forEach(s => {
          const li = document.createElement('li');
          li.textContent = s;
          sinsList.appendChild(li);
        });
      }

      document.getElementById('roast-results').classList.remove('hidden');
    }

    function resolveStudioRating(score) {
      if (score < 40) return { upper: 'CRIMINAL WASTE', title: 'Criminal Waste', tier: 'TIER::F', color: '#ef4444', bg: 'rgba(239, 68, 68, 0.13)', border: 'rgba(239, 68, 68, 0.5)' };
      if (score < 70) return { upper: 'SLOPPY AMATEUR', title: 'Sloppy Amateur', tier: 'TIER::C', color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.13)', border: 'rgba(245, 158, 11, 0.5)' };
      if (score < 88) return { upper: 'ACCEPTABLE CRAFT', title: 'Acceptable Craft', tier: 'TIER::A', color: '#22d3ee', bg: 'rgba(34, 211, 238, 0.13)', border: 'rgba(34, 211, 238, 0.5)' };
      return { upper: "CHEF'S TASTE", title: "Chef's Taste", tier: 'TIER::S+', color: '#10b981', bg: 'rgba(16, 185, 129, 0.14)', border: 'rgba(16, 185, 129, 0.55)' };
    }

    function renderSegBarClient(x, y, filled, total, color) {
      let out = '';
      for (let i = 0; i < total; i++) {
        const sx = (x + i * 7.2).toFixed(1);
        const on = i < filled;
        out += `<rect x="${sx}" y="${y}" width="5" height="6" rx="1.1" fill="${on ? color : '#162033'}" fill-opacity="${on ? '0.94' : '0.85'}"/>`;
      }
      return out;
    }

    function toggleFormatControls() {
      const format = document.getElementById('card-format')?.value || 'card';
      const badgeBox = document.getElementById('badge-control-box');
      if (format === 'badge') {
        badgeBox?.classList.remove('hidden');
      } else {
        badgeBox?.classList.add('hidden');
      }
    }

    function generateSvgString(rawUserIn, rawStyleIn, rawToneIn, rawArchetypeIn, score, themeKey = 'almanac') {
      if (themeKey === 'almanac') return GalleryPlates.card(rawUserIn, rawStyleIn, rawToneIn, rawArchetypeIn, score);
      const rawUser = String(rawUserIn || 'developer').replace(/^@/, '').slice(0, 26);
      const rawStyle = String(rawStyleIn || 'antfu').slice(0, 16);
      const rawTone = String(rawToneIn || 'karpathy').slice(0, 16);
      const rawArchetype = String(rawArchetypeIn || 'Anti-Slop Minimalist').slice(0, 28);
      const user = escapeXmlText(rawUser);
      const archetype = escapeXmlText(rawArchetype);
      const th = STUDIO_THEMES[themeKey] || STUDIO_THEMES.cyber;
      const rating = resolveStudioRating(score);
      const archConfig = STUDIO_ARCHETYPE_MAP[rawArchetype] || STUDIO_ARCHETYPE_MAP['Anti-Slop Minimalist'];

      const hexSig = computeHexSigClient(`${rawUser}:${rawStyle}:${rawTone}:${rawArchetype}:${score}`);
      const gaugeR = 39;
      const circumference = 2 * Math.PI * gaugeR;
      const strokeOffset = (circumference * (1 - score / 100)).toFixed(2);
      const archChipW = Math.min(285, Math.max(158, Math.round(rawArchetype.length * 7.3 + 42)));
      const styleText = `--style ${rawStyle}`;
      const toneText = `--tone ${rawTone}`;
      const styleChipW = Math.max(92, Math.round(styleText.length * 6.5 + 24));
      const toneChipW = Math.max(92, Math.round(toneText.length * 6.5 + 24));
      const toneChipX = styleChipW + 22;
      const signalBars = Math.max(1, Math.min(10, Math.round((score / 100) * 10)));
      const armorBars = score >= 85 ? 10 : score >= 70 ? 8 : score >= 50 ? 6 : 3;
      const taxLabel = score >= 80 ? '$0.00/YR SLOP TAX' : '$153/YR SLOP TAX';
      const taxColor = score >= 80 ? '#10b981' : '#f43f5e';
      const cliCmd = `npx taste-code blend --style ${rawStyle} --tone ${rawTone}`;
      const cursorX = Math.round(68 + (`~/taste-dna/@${rawUser}`).length * 6.8 + 7);

      return `<svg xmlns="http://www.w3.org/2000/svg" width="540" height="220" viewBox="0 0 540 220" fill="none">
        <defs>
          <clipPath id="sCardClip"><rect x="0.5" y="0.5" width="539" height="219" rx="14"/></clipPath>
          <linearGradient id="sBgCanvas" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="${th.bg0}"/><stop offset="52%" stop-color="${th.bg1}"/><stop offset="100%" stop-color="${th.bg2}"/>
          </linearGradient>
          <linearGradient id="sRimBorder" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="${th.primary}" stop-opacity="0.9"/>
            <stop offset="45%" stop-color="${th.secondary}" stop-opacity="0.35"/>
            <stop offset="100%" stop-color="${th.accent}" stop-opacity="0.85"/>
          </linearGradient>
          <linearGradient id="sGaugeArc" x1="0%" y1="100%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="${th.secondary}"/><stop offset="50%" stop-color="${th.primary}"/><stop offset="100%" stop-color="${rating.color}"/>
          </linearGradient>
          <pattern id="sBlueprint" width="36" height="36" patternUnits="userSpaceOnUse">
            <path d="M 36 0 L 0 0 0 36" fill="none" stroke="#94a3b8" stroke-width="0.5" stroke-opacity="0.06"/>
            <path d="M 18 16.5 V 19.5 M 16.5 18 H 19.5" stroke="#e2e8f0" stroke-width="0.6" stroke-opacity="0.1"/>
          </pattern>
        </defs>
        <g clip-path="url(#sCardClip)">
          <rect width="540" height="220" fill="url(#sBgCanvas)"/>
          <rect width="540" height="220" fill="url(#sBlueprint)"/>
          <rect width="540" height="33" fill="${th.chrome}" fill-opacity="0.9"/>
          <line x1="0" y1="33" x2="540" y2="33" stroke="#1e293b"/>
          <rect y="191" width="540" height="29" fill="${th.chrome}" fill-opacity="0.92"/>
          <line x1="0" y1="191" x2="540" y2="191" stroke="#1e293b"/>
        </g>
        <rect x="0.6" y="0.6" width="538.8" height="218.8" rx="14" stroke="url(#sRimBorder)" stroke-width="1.2"/>
        <path d="M 9 42 L 9 37 L 14 37" stroke="${th.primary}" stroke-opacity="0.55" stroke-width="1.2"/>
        <path d="M 531 42 L 531 37 L 526 37" stroke="${th.accent}" stroke-opacity="0.55" stroke-width="1.2"/>
        <g transform="translate(16, 11)">
          <circle cx="5" cy="5.5" r="4" fill="#ff5f56" fill-opacity="0.82"/>
          <circle cx="17" cy="5.5" r="4" fill="#ffbd2e" fill-opacity="0.82"/>
          <circle cx="29" cy="5.5" r="4" fill="#27c93f" fill-opacity="0.82"/>
          <text x="52" y="9.5" font-family="JetBrains Mono, monospace" font-size="11" font-weight="600" fill="#94a3b8">~/taste-dna/<tspan fill="#f8fafc" font-weight="700">@${user}</tspan></text>
          <rect x="${cursorX - 16}" y="0.5" width="6" height="10.5" rx="1" fill="${th.primary}"/>
        </g>
        <g transform="translate(344, 7)">
          <text x="0" y="13.5" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="#64748b">SIG:0x${hexSig}</text>
          <g transform="translate(86, 0)">
            <rect width="94" height="19" rx="9.5" fill="rgba(16,185,129,0.1)" stroke="rgba(16,185,129,0.38)"/>
            <circle cx="11" cy="9.5" r="2.6" fill="#34d399"/>
            <text x="20" y="12.8" font-family="JetBrains Mono, monospace" font-size="8.5" font-weight="700" fill="#34d399" letter-spacing="0.6">VERIFIED</text>
          </g>
        </g>
        <g transform="translate(22, 46)">
          <text x="0" y="8" font-family="JetBrains Mono, monospace" font-size="8.5" font-weight="700" fill="${th.primary}" letter-spacing="1.1">01<tspan fill="#64748b"> // ENGINEERING ARCHETYPE</tspan></text>
          <g transform="translate(0, 14)">
            <rect width="${archChipW}" height="26" rx="6" fill="${archConfig.bg}" stroke="${archConfig.border}"/>
            <rect x="0" y="4" width="2.5" height="18" rx="1" fill="${archConfig.color}"/>
            <g transform="translate(10, 6)"><path d="${archConfig.iconPath}" stroke="${archConfig.color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>
            <text x="30" y="17" font-family="Inter, sans-serif" font-size="12" font-weight="800" fill="${archConfig.color}">${archetype}</text>
          </g>
        </g>
        <g transform="translate(22, 98)">
          <text x="0" y="8" font-family="JetBrains Mono, monospace" font-size="8.5" font-weight="700" fill="${th.primary}" letter-spacing="1.1">02<tspan fill="#64748b"> // TASTE STACKING DNA</tspan></text>
          <g transform="translate(0, 14)">
            <rect width="${styleChipW}" height="24" rx="5" fill="${th.panel}" stroke="${th.accent}" stroke-opacity="0.4"/>
            <text x="10" y="15.5" font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="600" fill="${th.accent}">${escapeXmlText(styleText)}</text>
            <line x1="${styleChipW}" y1="12" x2="${toneChipX}" y2="12" stroke="#475569" stroke-width="1.2" stroke-dasharray="2 2"/>
            <circle cx="${styleChipW + 11}" cy="12" r="3.5" fill="${th.bg1}" stroke="${th.primary}" stroke-width="1.2"/>
            <g transform="translate(${toneChipX}, 0)">
              <rect width="${toneChipW}" height="24" rx="5" fill="${th.panel}" stroke="${th.secondary}" stroke-opacity="0.45"/>
              <text x="10" y="15.5" font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="600" fill="#e9d5ff">${escapeXmlText(toneText)}</text>
            </g>
          </g>
        </g>
        <g transform="translate(22, 149)">
          <text x="0" y="9" font-family="JetBrains Mono, monospace" font-size="9" font-weight="700" fill="#94a3b8">SIGNAL</text>
          ${renderSegBarClient(44, 2.5, signalBars, 10, rating.color)}
          <text x="122" y="9" font-family="JetBrains Mono, monospace" font-size="9" font-weight="700" fill="#cbd5e1">${score}%</text>
          <text x="160" y="9" font-family="JetBrains Mono, monospace" font-size="9" font-weight="700" fill="#94a3b8">ARMOR</text>
          ${renderSegBarClient(200, 2.5, armorBars, 10, th.accent)}
          <text x="278" y="9" font-family="JetBrains Mono, monospace" font-size="9" font-weight="700" fill="#cbd5e1">ON</text>
          <text x="0" y="25" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="600" fill="${taxColor}">${taxLabel}</text>
          <text x="122" y="25" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="600" fill="#94a3b8">DIFF-FIRST CONTRACT</text>
          <text x="252" y="25" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="${th.primary}">${rating.tier}</text>
        </g>
        <line x1="340" y1="44" x2="340" y2="181" stroke="#1e293b"/>
        <g transform="translate(440, 100)">
          <circle r="48" fill="none" stroke="#334155" stroke-width="1.5" stroke-dasharray="1.5 6.35" opacity="0.75"/>
          <circle r="30.5" fill="none" stroke="${th.accent}" stroke-width="0.9" stroke-dasharray="3 3" opacity="0.28"/>
          <circle r="${gaugeR}" fill="none" stroke="#131c2e" stroke-width="6.5"/>
          <circle r="${gaugeR}" fill="none" stroke="url(#sGaugeArc)" stroke-width="6.5" stroke-linecap="round" stroke-dasharray="${circumference.toFixed(2)}" stroke-dashoffset="${strokeOffset}" transform="rotate(-90)"/>
          <text y="3" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="25" font-weight="800" fill="#f8fafc">${score}</text>
          <text y="16" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700" fill="#64748b">/ 100</text>
        </g>
        <g transform="translate(362, 157)">
          <rect width="156" height="24" rx="5" fill="${rating.bg}" stroke="${rating.border}"/>
          <path d="M 5 5 L 5 19 M 151 5 L 151 19" stroke="${rating.color}" stroke-width="1.3" stroke-opacity="0.65"/>
          <text x="78" y="15.5" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="800" fill="${rating.color}" letter-spacing="0.9">${rating.upper}</text>
        </g>
        <g transform="translate(18, 209)">
          <text font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="700" fill="${th.primary}">❯</text>
          <text x="12" font-family="JetBrains Mono, monospace" font-size="10" font-weight="500" fill="#cbd5e1">${escapeXmlText(cliCmd)}</text>
          <text x="504" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="9" font-weight="800" fill="${th.primary}" letter-spacing="1.2">TASTE YOUR TASTE</text>
        </g>
      </svg>`;
    }

    function generateBadgeSvgString(type, rawStyle, rawTone, rawArchetype, score, themeKey = 'almanac') {
      const th = STUDIO_THEMES[themeKey] || STUDIO_THEMES.cyber;
      const rating = resolveStudioRating(score);
      let label = 'TASTE';
      let value = `${score}/100 · ${rating.title}`;
      let accentColor = rating.color;

      if (type === 'dna') {
        label = 'TASTE DNA'; value = `${rawStyle} + ${rawTone}`; accentColor = th.accent;
      } else if (type === 'archetype') {
        label = 'ARCHETYPE'; value = rawArchetype; accentColor = (STUDIO_ARCHETYPE_MAP[rawArchetype] && STUDIO_ARCHETYPE_MAP[rawArchetype].color) || th.primary;
      } else if (type === 'tax' || type === 'slop') {
        label = 'SLOP TAX';
        value = score >= 80 ? '$0.00/yr · Tax-Free' : '$153.70/yr · 31 Coffees';
        accentColor = score >= 80 ? '#10b981' : '#f43f5e';
      } else if (type === 'roast') {
        label = 'LINUS ROAST'; value = `${rating.title} [${rating.tier.replace('TIER::', '')}]`; accentColor = rating.color;
      }

      if (themeKey === 'almanac') return GalleryPlates.badge(label, value);
      const labelWidth = Math.round(label.length * 6.9 + 36);
      const valueWidth = Math.round(value.length * 6.85 + 52);
      const totalWidth = labelWidth + valueWidth;
      const activeBars = (type === 'dna' || type === 'archetype')
        ? 5
        : (type === 'tax' || type === 'slop')
          ? (score >= 80 ? 5 : 2)
          : Math.max(1, Math.min(5, Math.round((score / 100) * 5)));
      let bars = '';
      for (let i = 0; i < 5; i++) {
        const bx = (totalWidth - 30 + i * 4.5).toFixed(1);
        const bh = 5 + i * 2;
        const by = 19 - bh;
        const lit = i < activeBars;
        bars += `<rect x="${bx}" y="${by}" width="2.8" height="${bh}" rx="0.8" fill="${lit ? accentColor : '#1e293b'}" fill-opacity="${lit ? '0.95' : '0.8'}"/>`;
      }

      return `<svg xmlns="http://www.w3.org/2000/svg" width="${totalWidth}" height="28" viewBox="0 0 ${totalWidth} 28" fill="none">
        <defs>
          <clipPath id="sBadgeClip"><rect x="0.5" y="0.5" width="${totalWidth - 1}" height="27" rx="6"/></clipPath>
          <linearGradient id="sBadgeRim" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="${th.primary}" stop-opacity="0.85"/>
            <stop offset="50%" stop-color="${th.secondary}" stop-opacity="0.45"/>
            <stop offset="100%" stop-color="${accentColor}" stop-opacity="0.9"/>
          </linearGradient>
        </defs>
        <g clip-path="url(#sBadgeClip)">
          <rect width="${totalWidth}" height="28" fill="${th.bg0}"/>
          <polygon points="${labelWidth + 4},0 ${totalWidth},0 ${totalWidth},28 ${labelWidth - 4},28" fill="${th.bg1}"/>
          <polygon points="${labelWidth + 4},0 ${totalWidth},0 ${totalWidth},28 ${labelWidth - 4},28" fill="${accentColor}" fill-opacity="0.12"/>
          <line x1="${labelWidth + 4}" y1="0" x2="${labelWidth - 4}" y2="28" stroke="${accentColor}" stroke-opacity="0.55" stroke-width="1.2"/>
        </g>
        <rect x="0.5" y="0.5" width="${totalWidth - 1}" height="27" rx="6" stroke="url(#sBadgeRim)" stroke-width="1.1"/>
        <g transform="translate(9, 8)">
          <rect width="14" height="12" rx="2.5" fill="${th.panel}" stroke="${th.primary}" stroke-opacity="0.6"/>
          <path d="M 3.2 3.5 L 6.2 6 L 3.2 8.5 M 7.4 8.5 H 10.6" stroke="${th.primary}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>
        </g>
        <text x="28" y="17.8" font-family="JetBrains Mono, monospace" font-size="10.2" font-weight="800" fill="#e2e8f0" letter-spacing="0.7">${escapeXmlText(label)}</text>
        <text x="${labelWidth + 9}" y="17.8" font-family="JetBrains Mono, monospace" font-size="10.8" font-weight="700" fill="${accentColor}">${escapeXmlText(value)}</text>
        ${bars}
      </svg>`;
    }

    function updateLiveCard() {
      const format = document.getElementById('card-format')?.value || 'card';
      const user = document.getElementById('card-user')?.value || 'developer';
      const style = document.getElementById('card-style')?.value || 'antfu';
      const tone = document.getElementById('card-tone')?.value || 'karpathy';
      const archetype = document.getElementById('card-archetype')?.value || 'Anti-Slop Minimalist';
      const score = Math.max(10, Math.min(100, parseInt(document.getElementById('card-score')?.value, 10) || 94));
      const theme = document.getElementById('card-theme')?.value || 'almanac';
      const badgeType = document.getElementById('card-badge-type')?.value || 'score';

      const isBadge = format === 'badge';
      const svgString = isBadge
        ? generateBadgeSvgString(badgeType, style, tone, archetype, score, theme)
        : generateSvgString(user, style, tone, archetype, score, theme);

      const container = document.getElementById('live-card-container');
      if (container) container.innerHTML = svgString;

      const params = isBadge
        ? new URLSearchParams({ type: badgeType, style, tone, archetype, score: String(score), theme })
        : new URLSearchParams({ user, style, tone, archetype, score: String(score), theme });
      const endpoint = isBadge ? 'badge' : 'card';
      const md = `[![My Developer Taste](https://taste-your-taste.vercel.app/api/${endpoint}?${params.toString()})](https://github.com/joe1chief/taste-your-taste)`;

      const mdOut = document.getElementById('card-markdown-output');
      if (mdOut) mdOut.textContent = md;
    }

    function copyCardMarkdown() {
      const md = document.getElementById('card-markdown-output')?.textContent;
      if (md) {
        navigator.clipboard.writeText(md);
        showToast('Markdown embed snippet copied!');
      }
    }

    document.addEventListener('DOMContentLoaded', () => {
      updateBlendCommand();
      loadDnaPreset('karpathy');
      loadTaxSample();
      updateLiveCard();
    });
