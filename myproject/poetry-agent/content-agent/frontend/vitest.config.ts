import { defineConfig, mergeConfig } from 'vitest/config';
import viteConfig from './vite.config';

// 测试配置独立成文件，生产构建(vite build)不会加载 vitest。
export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      include: ['src/**/*.test.{ts,tsx}'],
      restoreMocks: true,
      css: false,
      // .env.local 用 VITE_AGENT_BFF_URL=/ 走 vite dev 代理,相对地址会让测试里的
      // new URL() 失败;测试固定一个绝对基址(与默认值一致),不依赖本地 dev 配置。
      env: { VITE_AGENT_BFF_URL: 'http://localhost:8100' },
    },
  }),
);
