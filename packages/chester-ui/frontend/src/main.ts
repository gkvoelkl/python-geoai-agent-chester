import { mount } from 'svelte'
import './app.css'
import App from './App.svelte'
import { apply } from './lib/theme'

apply()

const app = mount(App, {
  target: document.getElementById('app')!,
})

export default app
