import { Pagination } from '@astryxdesign/core/Pagination';
import { Button as AstryxButton } from '@astryxdesign/core/Button';
import type { MouseEvent, ReactNode } from 'react';

interface ButtonProps {
  label: string;
  variant?: 'primary' | 'secondary' | 'ghost' | 'destructive';
  /** 被规则挡住:仍可聚焦,靠 aria-describedby 读到原因;点击被吞掉。 */
  blocked?: boolean;
  describedBy?: string;
  busy?: boolean;
  type?: 'button' | 'submit' | 'reset';
  href?: string;
  icon?: ReactNode;
  onClick?: (event: MouseEvent<HTMLButtonElement>) => void;
}

export function Button({ label, variant = 'secondary', blocked = false, describedBy, busy = false, type = 'button', href, icon, onClick }: ButtonProps) {
  return (
    <AstryxButton
      label={label}
      variant={variant}
      type={href ? undefined : type}
      href={href}
      icon={icon}
      isLoading={busy}
      aria-disabled={blocked || undefined}
      aria-describedby={describedBy}
      onClick={event => {
        if (blocked) {
          event.preventDefault();
          return;
        }
        onClick?.(event);
      }}
    />
  );
}

/** 分页:offset/limit 换成页码,读屏能听到「第几页」。 */
export function Pager({
  offset,
  limit,
  hasMore,
  onChange,
}: {
  offset: number;
  limit: number;
  count: number;
  hasMore: boolean;
  onChange: (offset: number) => void;
}) {
  const size = Math.max(limit, 1);
  const page = Math.floor(offset / size) + 1;
  if (page === 1 && !hasMore) return null;
  return (
    <Pagination
      page={page}
      pageSize={size}
      hasMore={hasMore}
      variant="count"
      label="分页"
      onChange={next => onChange(Math.max(0, (next - 1) * size))}
    />
  );
}
