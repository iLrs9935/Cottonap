import { build } from 'esbuild'
import { readFileSync, writeFileSync } from 'node:fs'
const code = (
  await build({
    entryPoints: ['app.jsx'],
    bundle: true,
    jsxFactory: 'cottonElement',
    jsxFragment: 'React.Fragment',
    write: false,
    loader: { '.png': 'dataurl', '.webp': 'dataurl' },
    minify: true,
    legalComments: 'inline',
    target: 'chrome110',
  })
).outputFiles[0].text
const css = readFileSync('theme.css', 'utf8')
const html = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data: https://cdn.modrinth.com https://cdn-raw.modrinth.com https://media.forgecdn.net https://mediafilez.forgecdn.net https://mediafiles.forgecdn.net; style-src 'unsafe-inline'; script-src 'unsafe-inline' 'unsafe-eval'"><title>Cottonap · 棉眠</title><style>${css}</style></head><body><div id="root"></div><script>${code.replaceAll('</script>', '<\\/script>')}</script></body></html>`
writeFileSync('index.html', html)
