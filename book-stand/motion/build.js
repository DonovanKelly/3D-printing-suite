import { gzipSync } from 'node:zlib'
import { readFile, writeFile } from 'node:fs/promises'
import { build } from 'esbuild'

const js = await build({
  entryPoints: ['motion/player.js'],
  write: false,
  bundle: true,
  target: 'es2020',
  minify: true,
  plugins: [
    {
      name: 'compressed-cad',
      setup(es) {
        es.onLoad({ filter: /\.glb$/ }, async ({ path }) => ({
          contents: gzipSync(await readFile(path), { level: 9 }),
          loader: 'base64',
        }))
      },
    },
  ],
})
const script = js.outputFiles[0].text
const fragment = (await readFile('motion/player.html', 'utf8')).replace(
  '<!-- player -->',
  () => '<script>' + script + '</script>',
)
if (process.argv[2]) await writeFile(process.argv[2], fragment)
const page = await readFile('motion/standalone.html', 'utf8')
await writeFile(
  'Replay.html',
  page.replace('<!-- replay -->', () => fragment),
)
