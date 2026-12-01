import { defineConfig } from 'vitest/config'

export default defineConfig({
  test: {
    environment: 'node',
    // socket-mp/api-mp 引用 uni 全局；测试里用 fake 注入，但源码 import 求值时
    // 需要全局存在（vue 的 ref 在 node 下可用）。
    globals: false,
  },
})
