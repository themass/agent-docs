import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// The Studio talks only to agent-bff (VITE_AGENT_BFF_URL). It never receives a database credential,
// the Java internal-agent token, or the BFF-to-MCP control token.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5190,
    // 本地预览:把 /api/poetry/v1/agent/** 转给开发隧道里的 agent-bff(127.0.0.1:8100),
    // 避免开发期跨域,也不把任何凭据打进前端。
    proxy: {
      '/api/poetry/v1/agent': {
        target: 'http://127.0.0.1:8100',
        changeOrigin: true,
      },
    },
  },
});
