module.exports = {
  content: ['./docs/index.html', './docs/gallery.js', './docs/gallery-studio.js'],
  theme: { extend: { colors: {
        paper: 'var(--bg-page)', surface: 'var(--bg-surface)', subtle: 'var(--bg-subtle)',
        plate: 'var(--bg-plate)', ink: 'var(--ink-primary)', copy: 'var(--ink-secondary)',
        muted: 'var(--ink-muted)', line: 'var(--border-hairline)', navy: 'var(--accent-cobalt)',
        slate: 'var(--accent-steel)', alert: 'var(--status-alert-bg)', stamp: 'var(--bg-plate-plum)', rubric: 'var(--accent-terracotta)',
      } } }
};
