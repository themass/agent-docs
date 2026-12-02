import { createApp } from 'vue'
import App from './App.vue'
// §6.2 字族自托管（perf spec §A）：woff2 入库 public/fonts/，@font-face + size-adjust 回退度量在 styles.css
// （@fontsource 的 import 撤掉：同一批字体走 npm 路径就不能 preload，也不能给回退 face 配度量）。
import './styles.css'

createApp(App).mount('#app')
