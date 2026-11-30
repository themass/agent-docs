import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
// tang-paper 里点名的中文衬线字体是系统本地字体(Songti SC / STSong / Noto Serif CJK SC),
// 用 local() 声明加载,不下载 webfont —— astryx doctor 据此认定这些家族有人加载。
import '../themes/tang-paper/tang-paper.fonts.css';
// 微交互层(逐条批准的弹跳、勾画进来、按住确认)。不改颜色/间距,只加动效。
import './styles/motion.css';
import { Theme } from '@astryxdesign/core/theme';
import { App } from './app';
import { themes, defaultThemeSlug } from './astryx-themes';

const container = document.getElementById('root');
if (!container) throw new Error('缺少 #root 挂载点');
createRoot(container).render(
  <StrictMode>
    <Theme theme={themes[defaultThemeSlug]}>
      <App />
    </Theme>
  </StrictMode>,
);
