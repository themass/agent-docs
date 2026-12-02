#!/bin/bash
# 放量就绪度报表（只读）：每首有背景的诗离「读者可见」还差哪几道门。
#
# 为什么要它：库里 58 首有四层背景（V019–V079），线上读者只见 3 首。堵点不在内容
# 而在发布门（StudentSql 的 PUBLIC_* 谓词），但「先放哪首、各差什么」没有机器答案，
# 审核会话只能一首一首试。本脚本把门谓词逐条拆开数，给每个 work 一行：
#   正文门（text_version 过 PUBLIC_VERSION=已发布+已审+源 VERIFIED）
#   背景门（4 层各自的 claim 过 PUBLIC_CLAIM 与否——差在 status 还是源未 VERIFIED）
#   时间门（time.span FACT 已发布——audit C6 是 person/claim 发布前提）
#   课景门（poetry_script 过 PUBLIC_SCRIPT）
# 顺序建议按「差得最少」排，并列差集全在输出里，不做任何写操作。
#
# 在应用机上跑（secrets 只从服务器 config 读进变量，绝不打印）：
#   ssh 104 'bash /tmp/publish-readiness.sh'
# （scp 本文件到 /tmp 再跑；跑完删掉。）
set -u
C=/home/web/webroot/testserverV/config/bootstrap-prod.yml
DBU=$(sed -n '48p' "$C" | sed -E 's/^ *username:[[:space:]]*//' | tr -d '"')
DBW=$(sed -n '49p' "$C" | sed -E 's/^ *password:[[:space:]]*//' | tr -d '"')
H=mysql.sspacee.com; P=6666; D=vpn
q() { mysql -h"$H" -P"$P" -u"$DBU" -p"$DBW" -D "$D" --table -e "$1" 2>&1 | grep -v 'Warning'; }

GATE_W="w.status='PUBLISHED' AND w.reviewed_by IS NOT NULL AND TRIM(w.reviewed_by)!='' AND w.reviewed_at IS NOT NULL"
GATE_V="v.status='PUBLISHED' AND v.reviewed_by IS NOT NULL AND TRIM(v.reviewed_by)!='' AND v.reviewed_at IS NOT NULL"
GATE_S="s.verification_status='VERIFIED' AND s.verified_by IS NOT NULL AND TRIM(s.verified_by)!='' AND s.verified_at IS NOT NULL"
GATE_CL="cl.status='PUBLISHED' AND cl.reviewed_by IS NOT NULL AND TRIM(cl.reviewed_by)!='' AND cl.reviewed_at IS NOT NULL"
GATE_CIT="EXISTS (SELECT 1 FROM poetry_citation ci JOIN poetry_source s2 ON s2.id=ci.source_id WHERE ci.claim_id=cl.id AND TRIM(ci.locator)!='' AND s2.verification_status='VERIFIED' AND s2.verified_by IS NOT NULL AND TRIM(s2.verified_by)!='' AND s2.verified_at IS NOT NULL)"

echo '== 每首背景诗的门槛清单（差集=还差的门）=='
q "
SELECT w.id work,
  MAX($GATE_W) work_pub,
  (SELECT COUNT(*) FROM poetry_text_version v JOIN poetry_source s ON s.id=v.source_id
    WHERE v.work_id=w.id AND $GATE_V AND $GATE_S) text_ok,
  (SELECT COUNT(*) FROM poetry_background b JOIN poetry_claim cl ON cl.id=b.claim_id
    WHERE b.work_id=w.id) bg_claims,
  (SELECT COUNT(*) FROM poetry_background b JOIN poetry_claim cl ON cl.id=b.claim_id
    WHERE b.work_id=w.id AND $GATE_CL AND (cl.claim_kind='DRAMATIZATION' OR $GATE_CIT)) bg_ok,
  (SELECT COUNT(*) FROM poetry_claim cl WHERE cl.subject_id=w.id
    AND cl.property_key LIKE 'time.%' AND $GATE_CL) timespan_pub,
  (SELECT COUNT(*) FROM poetry_script sc WHERE sc.work_id=w.id
    AND sc.status='PUBLISHED' AND sc.bundle_hash IS NOT NULL AND TRIM(sc.bundle_hash)!='') script_ok
FROM poetry_content w
WHERE w.entity_type='WORK' AND EXISTS (SELECT 1 FROM poetry_background b WHERE b.work_id=w.id)
GROUP BY w.id ORDER BY work_pub DESC, bg_ok DESC, w.id" | head -80

echo
echo '== 背景引文所依源的验证状态（放量必须先翻的源，按承载 claim 数排序）=='
q "SELECT s.id, s.title, s.verification_status, COUNT(DISTINCT cl.id) claims_hung
FROM poetry_source s JOIN poetry_citation ci ON ci.source_id=s.id
 JOIN poetry_claim cl ON cl.id=ci.claim_id
WHERE cl.id LIKE 'claim-bg-%' AND s.verification_status!='VERIFIED'
GROUP BY s.id, s.title, s.verification_status
ORDER BY claims_hung DESC LIMIT 25"

echo
echo '== 卡点数汇总 =='
q "SELECT
 (SELECT COUNT(DISTINCT b.work_id) FROM poetry_background b) works_with_bg,
 (SELECT COUNT(*) FROM poetry_source WHERE verification_status='PENDING') pending_sources,
 (SELECT COUNT(*) FROM poetry_source WHERE verification_status='VERIFIED') verified_sources,
 (SELECT COUNT(*) FROM poetry_claim WHERE status='DRAFT') draft_claims"
