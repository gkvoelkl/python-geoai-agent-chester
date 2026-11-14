import { vitePreprocess } from '@sveltejs/vite-plugin-svelte'

/** @type {import("@sveltejs/vite-plugin-svelte").SvelteConfig} */
export default {
  preprocess: vitePreprocess(),
  // Runes only: models still write Svelte 4 (`export let`, `$:`, `on:click`); here that is
  // a compile error, not a habit that slips through (decided 2026-11-14, Phase UI.0).
  compilerOptions: { runes: true },
}
