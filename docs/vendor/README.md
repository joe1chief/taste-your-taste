# Vendored browser parser

The unmodified UMD browser bundle from [markdown-it 15.0.3](https://github.com/markdown-it/markdown-it/blob/15.0.3/CHANGELOG.md)
is served locally. Its license accompanies the bundle. It adds no CLI runtime or CDN dependency.

Source: [npm 15.0.3](https://www.npmjs.com/package/markdown-it/v/15.0.3), archive member
`package/dist/browser/markdown-it.umd.min.js`. The bundle's SHA-256 is
`391f2aa638e75e6c7859d0a5c5650ef0956722a45998f17e05b83bc655778e1e`.

The preview uses the parser's tokens, not its HTML output. Keep the DOM allowlist,
HTTPS link policy, image suppression and budget checks when upgrading.
