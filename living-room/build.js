import { readFile, writeFile } from 'node:fs/promises'
import { build } from 'esbuild'

const template = await readFile('src/template.html', 'utf8')
const license = await readFile('THREE-LICENSE.txt', 'utf8')
const result = await build({
  entryPoints: ['src/viewer.js'],
  bundle: true,
  write: false,
  format: 'iife',
  target: 'es2020',
  minify: true,
  legalComments: 'inline',
})
const js = result.outputFiles[0].text.replaceAll('</script', '<\\/script')
await writeFile(
  'index.html',
  template.replace('<!-- bundle -->', () => '<script>/* Three.js\n' + license + '*/\n' + js + '</script>'),
)
