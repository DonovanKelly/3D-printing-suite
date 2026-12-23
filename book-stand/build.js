import { readFile, writeFile } from 'node:fs/promises'
import { build } from 'esbuild'

const template = await readFile('src/stand.html', 'utf8')
const license = await readFile('node_modules/three/LICENSE', 'utf8')
const bundle = await build({
  entryPoints: ['src/viewer.js'],
  bundle: true,
  minify: true,
  write: false,
  loader: { '.glb': 'base64' },
  target: 'es2020',
  legalComments: 'inline',
})
const code = bundle.outputFiles[0].text.replaceAll('</script', '<\\/script')
await writeFile(
  'index.html',
  template.replace('<!-- code -->', () => '<script>/*\n' + license + '*/\n' + code + '</script>'),
)
