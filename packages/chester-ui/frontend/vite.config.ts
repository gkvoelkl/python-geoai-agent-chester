import { createHash } from 'node:crypto'
import { readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { defineConfig, type Plugin } from 'vite'
import { svelte } from '@sveltejs/vite-plugin-svelte'
import tailwindcss from '@tailwindcss/vite'

// The inputs of the build. `tests/test_ui_frontend.py` hashes the same list the same way:
// a checked-in `dist/` whose hash differs was built from other sources.
const INPUTS = ['src', 'public', 'index.html', 'package-lock.json', 'vite.config.ts', 'svelte.config.js']

function files(path: string): string[] {
  if (!statSync(path).isDirectory()) return [path]
  return readdirSync(path).flatMap((name) => files(join(path, name)))
}

export function sourceHash(root: string): string {
  const hash = createHash('sha256')
  const all = INPUTS.flatMap((p) => files(join(root, p))).map((p) => relative(root, p)).sort()
  for (const rel of all) {
    hash.update(rel.split('\\').join('/') + '\n')
    hash.update(readFileSync(join(root, rel)))
  }
  return hash.digest('hex')
}

function stampSourceHash(): Plugin {
  return {
    name: 'chester-source-hash',
    apply: 'build',
    closeBundle() {
      writeFileSync(join(__dirname, 'dist', 'source-hash.txt'), sourceHash(__dirname) + '\n')
    },
  }
}

export default defineConfig({
  plugins: [tailwindcss(), svelte(), stampSourceHash()],
  worker: { format: 'es' },
  server: { proxy: { '/api': 'http://127.0.0.1:8800' } },
  build: { outDir: 'dist', emptyOutDir: true, chunkSizeWarningLimit: 1500 },
})
