import type { ReactNode } from 'react';
import { List, ListItem } from '@astryxdesign/core/List';
import { Text } from '@astryxdesign/core/Text';
import type { StudioClaim } from '../api/types';
import { BASIS_LABEL, basisOfClaim, type Basis } from '../lib/trust';
import { CERTAINTY_LABEL, CLAIM_KIND_LABEL, labelOr } from '../lib/labels';

/**
 * 每句正文标来历:史实 / 解释 / 演绎 / 不可考。
 * 标记永远是文字(前缀或后缀),不靠颜色,读屏和高对比模式下同样成立。
 */
export function BasisText({
  basis,
  verified = true,
  children,
}: {
  basis: Basis | null;
  /** 仅对史实有意义:没有已核验出处的「史实」要显示「出处待核」。 */
  verified?: boolean;
  children: ReactNode;
}) {
  if (basis === null) {
    return (
      <Text>
        {children}
        <Text color="secondary"> (没挂上任何一条说法)</Text>
      </Text>
    );
  }
  if (basis === 'drama') {
    return (
      <Text>
        <Text weight="semibold">演绎:</Text>
        {children}
      </Text>
    );
  }
  if (basis === 'fact' && !verified) {
    return (
      <Text>
        {children}
        <Text color="secondary"> (出处还没核实)</Text>
      </Text>
    );
  }
  return (
    <Text>
      <Text color="secondary">{BASIS_LABEL[basis]}:</Text>
      {children}
      {basis === 'unknown' ? <Text color="secondary"> (不可考)</Text> : null}
    </Text>
  );
}

/** 给编辑的一句话:这些标记各自是什么意思。 */
export function BasisLegend() {
  return (
    <List density="compact" hasDividers={false}>
      <ListItem label="史实" description="有出处可依,出处页里能查到。" />
      <ListItem label="解释" description="我们对材料的理解,不是史料本身。" />
      <ListItem label="演绎" description="补出来的场景,只能当想象看,别当史实。" />
      <ListItem label="不可考" description="查不到定论,直说不可考,不留空白。" />
    </List>
  );
}

export function ClaimMeta({ claim }: { claim: StudioClaim }) {
  return (
    <Text type="supporting" color="secondary">
      {labelOr(CLAIM_KIND_LABEL, claim.claim_kind)} · {labelOr(CERTAINTY_LABEL, claim.certainty)}
    </Text>
  );
}

export { basisOfClaim };
