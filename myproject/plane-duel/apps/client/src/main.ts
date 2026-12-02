import { createApp } from 'vue'
import App from './App.vue'
// §6.2 字族自托管（perf spec §A）：只需 600/700（显示）+ 400/600（正文）；
// @fontsource 自带 font-display: swap。500 权重现网未用，不打包。
import '@fontsource/rajdhani/600.css'
import '@fontsource/rajdhani/700.css'
import '@fontsource/figtree/400.css'
import '@fontsource/figtree/600.css'
import './styles.css'

createApp(App).mount('#app')
