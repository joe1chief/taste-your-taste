# Gallery engraving

The canonical attribution and original image remain in taste-engraving.svg,
shared by the generated README mastheads. The Gallery serves a 620 × 452 WebP
render of that SVG to reduce the first-page payload.

After changing the SVG, regenerate with Chromium and Playwright Core:

```sh
npm install --prefix /tmp/taste-artwork playwright-core@1.65.2
CHROMIUM_PATH=/absolute/path/to/chromium \
PLAYWRIGHT_MODULE=/tmp/taste-artwork/node_modules/playwright-core \
node scripts/render_gallery_engraving.cjs
```

This tool is for asset generation only, not part of Pages runtime or Radar.
Review the rendered image and commit it with the updated checksums.
