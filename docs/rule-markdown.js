/* Archived Markdown is untrusted. Convert tokens to a small set of DOM nodes, never HTML. */
(function (root, create) {
  if (typeof module === 'object' && module.exports) {
    module.exports = create(require('./vendor/markdown-it-15.0.3.min.js'));
  } else {
    root.RuleMarkdown = create(root.markdownit);
  }
})(globalThis, function (markdownit) {
  'use strict';

  const limit = 128 * 1024;
  const parser = typeof markdownit === 'function'
    ? markdownit({ html: false, linkify: false, typographer: false, maxNesting: 20 })
    : null;
  const elements = new Map([
    ['paragraph', 'p'], ['blockquote', 'blockquote'], ['bullet_list', 'ul'],
    ['ordered_list', 'ol'], ['list_item', 'li'], ['strong', 'strong'], ['em', 'em'],
    ['s', 's'], ['table', 'table'], ['thead', 'thead'], ['tbody', 'tbody'],
    ['tr', 'tr'], ['th', 'th'], ['td', 'td'],
  ]);

  function linkTarget(href, source) {
    if (!href || /[\x00-\x20\x7f\\]/.test(href)) return null;
    try {
      const base = new URL(source);
      if (base.protocol !== 'https:' || base.hostname !== 'raw.githubusercontent.com' ||
          base.username || base.password || base.port ||
          !base.pathname.startsWith('/joe1chief/taste-your-taste/')) return null;
      const path = base.pathname.slice('/joe1chief/taste-your-taste/'.length);
      const revision = path.split('/')[0];
      if (!revision || !path.includes('/')) return null;
      const archive = `https://github.com/joe1chief/taste-your-taste/blob/${path}`;
      const absolute = /^https:\/\//i.test(href);
      if (!absolute && (/^[a-z][a-z0-9+.-]*:/i.test(href) || href.startsWith('/'))) return null;
      const resolved = new URL(href, archive);
      if (resolved.protocol !== 'https:' || resolved.username || resolved.password ||
          (!absolute && !resolved.pathname.startsWith(`/joe1chief/taste-your-taste/blob/${revision}/`))) return null;
      return resolved.href;
    } catch {
      return null;
    }
  }

  function render(doc, source, archiveUrl) {
    if (!parser || typeof source !== 'string' || source.length > limit) return null;
    const content = doc.createDocumentFragment();
    let count = 0;

    function append(tokens, parent) {
      const stack = [parent];
      for (const token of tokens) {
        if (++count > 12000) throw new RangeError('Markdown preview exceeds the node budget');
        const current = stack.at(-1);
        const type = token.type;
        if (type === 'inline') {
          append(token.children || [], current);
        } else if (type === 'text' || type === 'softbreak') {
          current.append(doc.createTextNode(type === 'softbreak' ? '\n' : token.content));
        } else if (type === 'hardbreak' || type === 'hr') {
          current.append(doc.createElement(type === 'hardbreak' ? 'br' : 'hr'));
        } else if (type === 'image') {
          const alt = (token.children || []).filter(t => t.type === 'text' || t.type === 'code_inline')
            .map(t => t.content).join('').trim();
          current.append(doc.createTextNode(alt ? `[Image: ${alt}]` : '[Image omitted]'));
        } else if (type === 'fence' || type === 'code_block' || type === 'code_inline') {
          const code = doc.createElement('code');
          code.textContent = token.content;
          if (type === 'code_inline') current.append(code);
          else {
            const pre = doc.createElement('pre');
            pre.append(code);
            current.append(pre);
          }
        } else if (type.endsWith('_open')) {
          const kind = type.slice(0, -5);
          let tag = elements.get(kind);
          let href;
          if (kind === 'heading') tag = /^h[1-6]$/.test(token.tag) ? token.tag : 'h3';
          if (kind === 'link') {
            href = linkTarget(token.attrGet('href'), archiveUrl);
            tag = href ? 'a' : 'span';
          }
          if (!tag) throw new TypeError('Unknown Markdown container');
          if (token.hidden) {
            stack.push(current);
            continue;
          }
          const node = doc.createElement(tag);
          if (href) {
            node.setAttribute('href', href);
            node.setAttribute('target', '_blank');
            node.setAttribute('rel', 'noopener noreferrer');
          }
          if (kind === 'ordered_list' && /^\d{1,9}$/.test(token.attrGet('start') || '')) {
            node.setAttribute('start', token.attrGet('start'));
          }
          current.append(node);
          stack.push(node);
        } else if (type.endsWith('_close')) {
          stack.pop();
        }
      }
    }

    try {
      append(parser.parse(source, {}), content);
      return content;
    } catch {
      return null;
    }
  }

  return { render };
});
