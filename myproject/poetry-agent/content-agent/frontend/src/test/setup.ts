import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach, vi } from 'vitest';

// jsdom 31 有 HTMLDialogElement 但没有实现 showModal/show/close(浏览器都有)。
// Astryx Dialog 用原生 <dialog>,缺这些会在 effect 里抛错并把整页崩进 ErrorBoundary。
// 按规范语义用 open 属性补上:打开时除 open 属性外无副作用,关闭时派发 close 事件。
if (typeof window.HTMLDialogElement !== 'undefined' && !window.HTMLDialogElement.prototype.showModal) {
  const setModal = function (this: HTMLDialogElement) {
    if (this.open) return;
    this.setAttribute('open', '');
  };
  window.HTMLDialogElement.prototype.showModal = setModal;
  window.HTMLDialogElement.prototype.show = setModal;
  window.HTMLDialogElement.prototype.close = function (this: HTMLDialogElement, returnValue?: string) {
    if (!this.open) return;
    if (returnValue !== undefined) this.returnValue = returnValue;
    this.removeAttribute('open');
    this.dispatchEvent(new window.Event('close', { bubbles: true }));
  };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
  window.sessionStorage.clear();
  window.location.hash = '';
});
