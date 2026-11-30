// copy-modify 自 github.com/guanmo-ai/ui-moments(MIT, gallery/originals/index.html 的 hold-to-confirm)。
// 用途:驳回这类不可逆操作没有 undo,把摩擦做进按钮本身——按住 1.1 秒灌满进度才提交;
// 快速点击不提交,只出一句说明。视觉在 styles/motion.css(灌进度 + 抖字)。
// 无障碍:键盘空格/回车按住同样计时;提示走 role="status";减少动效只杀动画不杀计时
// (参考实现同样的决定:摩擦必须在,不然 a11y 设置反倒把防误触拆了)。
import { useEffect, useRef, useState } from 'react';
import { Button } from './ui';

const HOLD_MS = 1100;   // 参考实现的灌满时长
const TAP_MS = 240;     // 短于这个时长的点击算误触

/** 勾画进来:挂上即自绘一条 stroke(actions.html 的 .check 部分)。 */
export function CheckGlyph({ size = 16 }: { size?: number }) {
  return (
    <svg className="od-draw" width={size} height={size} viewBox="0 0 20 20" aria-hidden="true">
      <path d="M4.5 10.5l3.5 3.5 7.5-8" />
    </svg>
  );
}

/**
 * 按住才提交的按钮。onConfirm 只在按住满时长后调用一次;
 * 误触(快速点击/按一下就放/被打断)通过 onHint 把提示文本交给调用方渲染。
 */
export function HoldButton({
  label,
  onConfirm,
  onHint,
}: {
  label: string;
  onConfirm: () => void;
  onHint: (hint: string | null) => void;
}) {
  const [fill, setFill] = useState(0);
  const [holding, setHolding] = useState(false);
  const raf = useRef(0);
  const startAt = useRef(0);
  // onHint/释放逻辑每帧都是新闭包:监听器只挂一次,经 ref 读最新版本。
  const onHintRef = useRef(onHint);
  onHintRef.current = onHint;

  const stop = () => {
    if (raf.current) cancelAnimationFrame(raf.current);
    raf.current = 0;
    setHolding(false);
    setFill(0);
  };

  const begin = () => {
    if (raf.current) return;
    startAt.current = performance.now();
    setHolding(true);
    onHint(null);
    const tick = () => {
      const t = (performance.now() - startAt.current) / HOLD_MS;
      if (t >= 1) {
        raf.current = 0;
        setHolding(false);
        setFill(0);
        onConfirm();   // 调用方随后会卸载本按钮(对话框关闭/状态变化)
        return;
      }
      setFill(t);
      raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
  };

  // 松开/打断统一在这里收口:按钮上的 keyup 会晚于 React 挂 effect,所以监听挂一次全局的
  // (参考实现 bindDrag 在 window 上接 pointerup/blur/contextmenu/visibilitychange)。
  // 计时已满时 raf 归零,这里自动变哑——不会事后补一句误触提示。
  const releaseRef = useRef<(why: string) => void>(() => {});
  releaseRef.current = (why: string) => {
    if (!raf.current) return;
    const elapsed = performance.now() - startAt.current;
    stop();
    onHintRef.current(elapsed < TAP_MS
      ? '驳回是不可逆的:按住不放 1 秒,进度灌满才提交。'
      : why);
  };

  useEffect(() => {
    const onUp = () => releaseRef.current('手松开了,还差一点。重新按满 1 秒才算数。');
    const onCancel = () => releaseRef.current('按住被打断了,没提交。重新按满 1 秒才算数。');
    const onKey = (e: KeyboardEvent) => { if (e.key === ' ' || e.key === 'Enter') onUp(); };
    window.addEventListener('pointerup', onUp);
    window.addEventListener('blur', onCancel);
    window.addEventListener('contextmenu', onCancel);
    document.addEventListener('visibilitychange', onCancel);
    window.addEventListener('keyup', onKey);
    return () => {
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('blur', onCancel);
      window.removeEventListener('contextmenu', onCancel);
      document.removeEventListener('visibilitychange', onCancel);
      window.removeEventListener('keyup', onKey);
      if (raf.current) cancelAnimationFrame(raf.current);
    };
  }, []);

  return (
    <Button
      label={label}
      variant="primary"
      className="od-hold"
      data-holding={holding ? 'on' : undefined}
      // 进度画在按钮自己的 background-image 上(Astryx 占用了伪元素做按压层);
      // 不按住就不接管 background-image,让 Astryx 自己的按压层照常。
      style={holding
        ? { backgroundImage: `linear-gradient(90deg, color-mix(in srgb, var(--color-accent) 32%, transparent) ${Math.round(fill * 100)}%, transparent ${Math.round(fill * 100)}%)` }
        : undefined}
      onPointerDown={begin}
      onKeyDown={event => {
        if ((event.key === ' ' || event.key === 'Enter') && !event.repeat) {
          event.preventDefault();   // 吞掉原生 click,激活改由计时满时触发
          begin();
        }
      }}
    />
  );
}
