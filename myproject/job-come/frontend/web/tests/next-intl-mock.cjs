// Node tests render components outside the Next.js request, so next-intl has no
// provider to read from. These helpers give those renderers the same zh-CN catalog
// the app ships, keeping the Chinese assertions valid without a provider.
const { createTranslator } = require("next-intl");

const messages = require("../messages/zh-CN.json");
const locale = "zh-CN";

function translator(namespace) {
  return createTranslator({ locale, messages, namespace });
}

function useTranslations(namespace) {
  return translator(namespace);
}

function useLocale() {
  return locale;
}

function getTranslations(arg) {
  const namespace = typeof arg === "string" ? arg : arg?.namespace;
  return translator(namespace);
}

function setRequestLocale() {}

module.exports = {
  locale,
  messages,
  translator,
  useTranslations,
  useLocale,
  getTranslations,
  setRequestLocale,
};
