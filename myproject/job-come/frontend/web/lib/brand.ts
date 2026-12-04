/** User-facing product assistant name (JobCome → 舟卡). */
export const ZHOUKA_NAME = "舟卡";

/** Avatar mark in the agent chrome (JC = JobCome / 舟卡). */
export const PRODUCT_MARK = "JC";

/** Product naming — keep tab titles short; put features in meta description. */
export const PRODUCT_NAME = "舟卡";
export const PRODUCT_NAME_EN = "JobCome";

/** Browser tab: brand lockup only (no feature laundry list). */
export const DOCUMENT_TITLE = `${PRODUCT_NAME} · ${PRODUCT_NAME_EN}`;

/** Inner routes: `简历优化 · 舟卡` via Next `title.template`. */
export const DOCUMENT_TITLE_TEMPLATE = `%s · ${PRODUCT_NAME}`;

/** Auth / hero eyebrow — emotional, matches 舟 (voyage) brand. */
export const PRODUCT_TAGLINE = "走好下一段职业航程";

/** SEO, link previews — capabilities belong here. */
export const DOCUMENT_DESCRIPTION =
  "舟卡（JobCome）帮助知识工作者整理职业档案、优化简历、匹配岗位、模拟面试与复盘，从容走向下一份更好的工作。";

/** "关于" page copy and contact info. */
export const ABOUT_COMPANY_NAME = "sspacee";
export const ABOUT_COMPANY_INTRO =
  "舟卡（JobCome）是 sspacee 打造的专业简历优化官：帮你梳理职业经历、按岗位重新包装表达、对齐目标公司的招聘语言，陪你把每一次投递都准备到位，剑指 Offer。";
export const ABOUT_CONTACT_EMAIL = "justbegin010@gmail.com";
export const ABOUT_CONTACT_EXTRA: string | null = null; // 可选：客服电话 / 工作时间 / 公司地址等

export type BrandForLocale = {
  productName: string;
  documentTitle: string;
  documentTitleTemplate: string;
  tagline: string;
  description: string;
  aboutIntro: string;
  ogLocale: string;
};

export function brandForLocale(locale: string): BrandForLocale {
  if (locale === "zh-TW") {
    return {
      productName: PRODUCT_NAME,
      documentTitle: DOCUMENT_TITLE,
      documentTitleTemplate: DOCUMENT_TITLE_TEMPLATE,
      tagline: PRODUCT_TAGLINE,
      description:
        "舟卡（JobCome）幫助知識工作者整理職涯檔案、最佳化履歷、媒合職缺、模擬面試與複盤，從容走向下一份更好的工作。",
      aboutIntro:
        "舟卡（JobCome）是 sspacee 打造的專業履歷最佳化助手：幫你梳理職涯經歷、依職缺重新包裝表達、對齊目標公司的招募語言，陪你把每一次投遞都準備到位，劍指 Offer。",
      ogLocale: "zh_TW",
    };
  }
  if (locale !== "zh-CN") {
    return {
      productName: PRODUCT_NAME_EN,
      documentTitle: `${PRODUCT_NAME_EN} · ${PRODUCT_NAME}`,
      documentTitleTemplate: `%s · ${PRODUCT_NAME_EN}`,
      tagline: "Chart your next career move",
      description:
        "JobCome helps knowledge workers structure their career profile, tailor resumes to target roles, match job descriptions, and run mock interviews with actionable reviews.",
      aboutIntro:
        "JobCome (舟卡) is a dedicated resume & interview co-pilot built by sspacee: we help you clarify real work history, reframe achievements for target roles, and prepare thoroughly for every application.",
      ogLocale: "en_US",
    };
  }
  return {
    productName: PRODUCT_NAME,
    documentTitle: DOCUMENT_TITLE,
    documentTitleTemplate: DOCUMENT_TITLE_TEMPLATE,
    tagline: PRODUCT_TAGLINE,
    description: DOCUMENT_DESCRIPTION,
    aboutIntro: ABOUT_COMPANY_INTRO,
    ogLocale: "zh_CN",
  };
}
