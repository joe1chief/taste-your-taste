/* Browser-only specimen plates. Palette and fonts are shared with the gallery. */
window.GalleryPlates = (() => {
  const escape = value => String(value ?? '').replace(/[&<>"']/g, ch => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;'
  })[ch]);
  const clip = (value, len) => {
    const chars = Array.from(String(value ?? ''));
    return chars.length <= len ? chars.join('') : chars.slice(0, len - 1).join('') + '…';
  };
  const num = value => Number.isFinite(Number(value)) ? Number(value) : 0;
  const usd = value => '$' + num(value).toFixed(2);
  const select = key => getComputedStyle(document.documentElement).getPropertyValue(`--${key}`).trim();
  const colors = () => ({
    paper: select('bg-page'), surface: select('bg-surface'), plate: select('bg-plate'), ink: select('ink-primary'),
    soft: select('ink-secondary'), muted: select('ink-muted'), axis: select('ink-muted'), grid: select('border-grid'), line: select('border-hairline'), inner: select('border-grid'), navy: select('accent-cobalt'),
    slate: select('accent-steel'), cobaltVivid: select('accent-cobalt-vivid'), coral: select('accent-coral'), plum: select('accent-plum'), plumWash: select('bg-plate-plum'), terraWash: select('bg-plate-terra'), rubric: select('accent-terracotta'),
    mono: select('font-mono'), serif: select('font-serif'), lining: select('font-lining'),
  });
  const rect = (x, y, w, h, fill, stroke = 'none', radius = 0) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}"${radius ? ` rx="${radius}"` : ''} fill="${fill}" stroke="${stroke}"/>`;
  const rule = (x1, y1, x2, y2, color, dash = '') =>
    `<path d="M${x1} ${y1}H${x2}V${y2}" fill="none" stroke="${color}"${dash ? ' stroke-dasharray="3 3"' : ''}/>`;
  const text = (p, x, y, value, opts = {}) =>
    `<text x="${x}" y="${y}" font-family="${escape(opts.lining ? p.lining : opts.serif ? p.serif : p.mono)}" font-size="${opts.size ?? 11}" fill="${opts.color ?? p.ink}" text-anchor="${opts.anchor ?? 'start'}"${opts.bold || opts.serif ? ' font-weight="500"' : ''}>${escape(value)}</text>`;
  const svg = (label, width, height, content) =>
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-label="${escape(label)}"><title>${escape(label)}</title><style>text{font-variant-numeric:lining-nums tabular-nums;font-feature-settings:"lnum" 1,"tnum" 1}</style>${content}</svg>`;
  const frame = (p, w, h, inner = 'none') => rect(.5, .5, w - 1, h - 1, p.paper, p.line, 2) +
    rect(5.5, 5.5, w - 11, h - 11, inner, p.inner);

  function dna(profile) {
    const p = colors();
    const genes = profile.genes ?? [];
    const tone = [p.cobaltVivid, p.coral, p.plum];
    const plotX = 154, plotEnd = 457;
    const grid = [0, 25, 50, 75, 100].map(n => {
      const x = plotX + (plotEnd - plotX) * n / 100;
      return rule(x, 126, x, 206, p.grid) + text(p, x, 218, n === 100 ? '100%' : n,
        { size: 9, anchor: 'middle', color: p.axis });
    }).join('');
    const rows = genes.slice(0, 3).map((g, i) => {
      const y = 140 + i * 26, percent = Math.max(0, Math.min(100, num(g.percent)));
      const end = plotX + (plotEnd - plotX) * percent / 100;
      const color = tone[i];
      return rule(24, y + 12, 516, y + 12, p.grid) +
        text(p, 24, y + 4, clip(g.name, 18), { size: 11, bold: true }) +
        `<line x1="${plotX}" y1="${y}" x2="${end}" y2="${y}" stroke="${color}" stroke-width="1.5"${i === 2 ? ' stroke-dasharray="3 3"' : ''}/>` +
        `<circle cx="${end}" cy="${y}" r="3" fill="${color}"/>` +
        text(p, 513, y + 4, percent + '%', { anchor: 'end', color: p.navy });
    }).join('');
    const stats = [['COMMITS',profile.totalCommits ?? profile.commits],['DEPS',profile.deps],['FN LOC',profile.fnLoc],['TESTS',num(profile.testPct)+'%']];
    const cells = stats.map(([label,value],i) => {
      const left=24+i*123;
      return rect(left,252,123,34,p.plate,p.line) + text(p,left+7,266,label,{size:8,color:p.soft}) +
        text(p,left+7,280,clip(value ?? '—',15),{bold:true,color:p.navy});
    }).join('');
    return svg('Code Genome specimen card', 540, 300,
      frame(p,540,300) + text(p,24,32,'SPECIMEN 01 // CODE GENOME WRAPPED',{bold:true,color:p.navy}) +
      text(p,516,32,'@'+clip(profile.author,22),{anchor:'end',color:p.soft}) + rule(24,43,516,43,p.line) +
      text(p,24,75,clip(profile.mbtiTitle ?? profile.repoName,38),{serif:true,size:27}) +
      text(p,24,99,clip([profile.genotype,profile.chronotype,profile.repoName].filter(Boolean).join(' · '),71),{color:p.navy}) +
      text(p,24,119,'HEURISTIC SIMILARITY BY ARCHETYPE',{size:9,color:p.soft}) + grid + rows +
      text(p,24,238,'SOLID · PRIMARY / SECONDARY    DASHED · THIRD',{size:9,color:p.soft}) + cells);
  }

  function tax(report, zigzag, barcode) {
    const p=colors(), rows=report.items?.length ? report.items :
      [{ label: 'No taxable prompt filler', hint:'No detected charges', count:0, annualUsd:0 }];
    const w=440,h=302+rows.length*34;
    const top=99, ruleY=top+rows.length*34;
    const stamp=report.taxFree?p.navy:p.rubric;
    const entries=rows.map((entry,i)=>{
      const y=top+i*34;
      return text(p,43,y,`${num(entry.count)}×`,{color:p.soft}) +
        text(p,83,y,clip(entry.label,34),{size:10,bold:true}) +
        text(p,397,y,usd(entry.annualUsd),{anchor:'end',bold:true}) +
        text(p,83,y+14,clip(entry.hint,49),{size:9,color:p.soft}) +
        rule(43,y+21,397,y+21,p.line,'dash');
    }).join('');
    return svg('Letterpress Slop Tax receipt',w,h,
      rect(0,0,w,h,p.plate) + `<polygon points="${zigzag(20,11,w-40,h-30,24,5)}" fill="${p.paper}" stroke="${p.line}"/>` +
      text(p,220,38,'AI Slop Tax Receipt',{size:24,anchor:'middle'}) +
      text(p,220,55,'BUREAU OF CONTEXT WINDOW ECONOMICS',{anchor:'middle',size:9,color:p.soft}) +
      rule(43,66,397,66,p.line,'dash') + text(p,43,82,'QTY   TAXABLE PROMPT OFFENSE',{color:p.soft,size:10}) +
      text(p,397,82,'USD / YR',{anchor:'end',size:10,color:p.soft}) + entries +
      text(p,43,ruleY+14,`PROMPT CONTEXT: ${num(report.totalWastedTokens)} / ${num(report.originalTokens)} TOKENS`,{size:9,color:p.soft}) +
      text(p,43,ruleY+32,`ANNUAL CONTEXT INJECTIONS: ${num(report.annualInjections).toLocaleString('en-US')}`,{size:9,color:p.soft}) +
      rect(43,ruleY+44,354,63,report.taxFree ? p.plate : p.terraWash,stamp)+rect(47,ruleY+48,346,55,'none',stamp) +
      text(p,55,ruleY+66,'ANNUAL SLOP TAX',{color:stamp,bold:true}) +
      text(p,386,ruleY+85,usd(report.totalAnnualUsd)+'/YR',{anchor:'end',serif:true,size:29,color:stamp,lining:true}) +
      text(p,43,ruleY+126,report.taxFree ? 'TAX-EXEMPT' : `EQUIVALENT TO ${num(report.icedAmericanos)} ICED AMERICANOS`,{color:p.soft,size:9}) +
      barcode(68,ruleY+139,304,26,String(num(report.totalWastedTokens)),p.ink)+
      text(p,220,ruleY+181,'TASTE-YOUR-TASTE',{size:9,anchor:'middle',color:p.soft}));
  }

  function card(user, style, tone, archetype, rawScore) {
    const p=colors(), score=Math.max(0,Math.min(100,num(rawScore)));
    const dial = [44,52,60].map(r => `<circle cx="439" cy="123" r="${r}" fill="none" stroke="${p.line}"/>`).join('');
    const arc = `<circle cx="439" cy="123" r="52" fill="none" stroke="${p.cobaltVivid}" stroke-width="4" pathLength="100" stroke-dasharray="${score} 100" transform="rotate(-90 439 123)"/>`;
    const ticks=Array.from({length:20},(_,i)=>{
      const a=i*Math.PI/10; const point=r=>[439+Math.cos(a)*r,123+Math.sin(a)*r].map(v=>v.toFixed(1)).join(' ');
      return `<path d="M${point(57)}L${point(59)}" stroke="${p.slate}"/>`;
    }).join('');
    return svg('Editorial Taste Dossier',540,220,frame(p,540,220,p.surface) +
      text(p,24,35,'TASTE DOSSIER // @'+clip(user || 'developer',28),{bold:true,color:p.navy}) +
      text(p,516,35,'SPECIMEN',{anchor:'end',size:9,color:p.soft}) + rule(24,45,516,45,p.line) +
      text(p,24,91,clip(archetype,25),{serif:true,size:28}) +
      text(p,24,113,'DEVELOPER STYLE PROFILE',{color:p.soft,size:9}) +
      rect(24,132,147,25,p.plumWash,p.line) + text(p,32,148,'--style '+clip(style,15),{size:10,color:p.plum}) +
      rect(179,132,147,25,p.plumWash,p.line) + text(p,187,148,'--tone '+clip(tone,15),{size:10,color:p.plum}) +
      dial+arc+ticks+text(p,439,129,score,{lining:true,size:27,anchor:'middle',color:p.navy}) +
      text(p,439,146,'/ 100',{size:8,anchor:'middle',color:p.soft}) +
      rule(24,188,516,188,p.line) + text(p,24,205,'TASTE-YOUR-TASTE / ARCHIVAL ALMANAC',{size:9,color:p.soft}));
  }

  function badge(label, value) {
    const p=colors(), key=String(label).toUpperCase(), val=clip(value,48);
    const keyWidth=key.length*7+22, width=keyWidth+Array.from(val).length*7+22;
    return svg(`${key}: ${val}`,width,29,
      rect(.5,.5,width-1,28,p.plate,'none',2) +
      `<path d="M${keyWidth + .5} .5H2.5a2 2 0 0 0-2 2v24a2 2 0 0 0 2 2H${keyWidth + .5}Z" fill="${p.navy}"/>` +
      rect(.5,.5,width-1,28,'none',p.line,2) +
      text(p,10,18,key,{bold:true,color:p.paper}) + text(p,keyWidth+11,18,val,{bold:true,color:p.ink}));
  }
  return { dna, tax, card, badge };
})();
