/**
 * 场地目录 → 门票档显示模型（ops plan Task 10，Review Focus #5）。
 *
 * 实现上收到 shared venueFee（三端共用同一回退口径：venues=null → TICKETS 打包
 * 常量逐值回退；行缺失 = 运营停用 → null 禁用）。本文件保留为 client 侧入口，
 * 视图从这里导入，测试也钉这里。
 */
export { venueFee, type TicketPrice } from '@plane-duel/shared'
