#!/bin/bash
# 背景正文管线黑话检测（只读）：poetry_background.body_text 里泄漏的内部引用清单。
#
# 为什么：学生端 pack 直接把 body_text 呈现给读者。2026-12-02 抽检发现 46 首的
# 140 行里混着生成管线的话——「V035 已立」「ws 页」「闭域」「快照」「在册」「机器断言」
# 「恰一」「全零」——读者读到的是证据链工序，不是诗。春晓四条已改写过（12-02 下午），
# 其余在放量前必须同口径改写。本脚本给出逐首清单（id+层+命中词），改写走
# PUT /draft/background/{id}（PUBLISHED 行改 body 即刻进 pack，claims/citations 不动），
# 检测口径与改写验收都用本脚本：重跑后命中应只剩可接受项。
#
# 在应用机上跑：scp 到 /tmp 再 ssh bash，跑完删。secrets 只读进变量，绝不打印。
set -u
C=/home/web/webroot/testserverV/config/bootstrap-prod.yml
DBU=$(sed -n '48p' "$C" | sed -E 's/^ *username:[[:space:]]*//' | tr -d '"')
DBW=$(sed -n '49p' "$C" | sed -E 's/^ *password:[[:space:]]*//' | tr -d '"')
mysql -hmysql.sspacee.com -P6666 -u"$DBU" -p"$DBW" -D vpn --table -e "
SELECT b.work_id, b.layer, b.id,
  CONCAT_WS(',',
    IF(b.body_text LIKE '%闭域%','闭域',NULL),
    IF(b.body_text LIKE '%快照%','快照',NULL),
    IF(b.body_text LIKE '%在册%','在册',NULL),
    IF(b.body_text LIKE '%机器断言%','断言',NULL),
    IF(b.body_text REGEXP 'V0[0-9]{2}','V0xx',NULL),
    IF(b.body_text LIKE '%ws 页%','ws页',NULL),
    IF(b.body_text LIKE '%恰一%','恰一',NULL),
    IF(b.body_text LIKE '%全零%','全零',NULL),
    IF(b.body_text LIKE '%poem 块%','poem块',NULL)) leaks
FROM poetry_background b
WHERE b.body_text LIKE '%闭域%' OR b.body_text LIKE '%快照%' OR b.body_text LIKE '%在册%'
   OR b.body_text LIKE '%机器断言%' OR b.body_text REGEXP 'V0[0-9]{2}'
   OR b.body_text LIKE '%ws 页%' OR b.body_text LIKE '%恰一%' OR b.body_text LIKE '%全零%'
   OR b.body_text LIKE '%poem 块%'
ORDER BY b.work_id, b.layer" 2>&1 | grep -v 'Warning'
