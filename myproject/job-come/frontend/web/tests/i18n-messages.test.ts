import { describe, expect, test } from "vitest";

import de from "@/messages/de.json";
import en from "@/messages/en.json";
import es from "@/messages/es.json";
import fr from "@/messages/fr.json";
import ja from "@/messages/ja.json";
import ko from "@/messages/ko.json";
import zhCN from "@/messages/zh-CN.json";
import zhTW from "@/messages/zh-TW.json";
import { routing } from "@/i18n/routing";
import { UI_LOCALES } from "@/lib/locale";
import { brandForLocale, PRODUCT_NAME, PRODUCT_NAME_EN } from "@/lib/brand";
import { ApiError } from "@/lib/api/errors";
import { CODE_MESSAGES, ERROR_COPY, STATUS_MESSAGES } from "@/lib/api/error-messages";
import { userFacingApiError } from "@/lib/api/user-error";
import { formatDateTime, formatNumber, formatShortDateTime } from "@/lib/datetime";
import { parseProgressState } from "@/lib/profile-parse";
import { computeWorkflowSteps } from "@/lib/resume-workflow";

const CATALOGS: Record<string, unknown> = {
  "zh-CN": zhCN,
  "zh-TW": zhTW,
  en,
  ja,
  ko,
  fr,
  es,
  de,
};

function collectShape(node: unknown, prefix = ""): Record<string, string> {
  const out: Record<string, string> = {};
  if (Array.isArray(node)) {
    out[prefix] = `array[${node.length}]`;
    node.forEach((item, idx) => {
      Object.assign(out, collectShape(item, `${prefix}[${idx}]`));
    });
    return out;
  }
  if (node !== null && typeof node === "object") {
    for (const [k, v] of Object.entries(node as Record<string, unknown>)) {
      const next = prefix ? `${prefix}.${k}` : k;
      Object.assign(out, collectShape(v, next));
    }
    return out;
  }
  out[prefix] = typeof node;
  return out;
}

function collectLeafStrings(node: unknown, prefix = ""): Array<{ path: string; value: string }> {
  if (typeof node === "string") {
    return [{ path: prefix, value: node }];
  }
  if (Array.isArray(node)) {
    return node.flatMap((item, idx) => collectLeafStrings(item, `${prefix}[${idx}]`));
  }
  if (node !== null && typeof node === "object") {
    return Object.entries(node as Record<string, unknown>).flatMap(([k, v]) =>
      collectLeafStrings(v, prefix ? `${prefix}.${k}` : k),
    );
  }
  return [];
}

describe("i18n locale registry", () => {
  test("routing and UI_LOCALES agree, in order", () => {
    expect([...routing.locales]).toEqual([...UI_LOCALES]);
    expect(new Set(routing.locales).size).toBe(routing.locales.length);
  });

  test("every locale has a catalog file", () => {
    expect(Object.keys(CATALOGS).sort()).toEqual([...routing.locales].sort());
  });
});

describe("i18n message catalogs (all locales vs en)", () => {
  test("every locale has the identical key tree and array lengths as en", () => {
    const enShape = collectShape(en);
    for (const locale of routing.locales) {
      expect(collectShape(CATALOGS[locale]), locale).toEqual(enShape);
    }
  });

  test("no leaf translation is empty or whitespace-only in any locale", () => {
    for (const locale of routing.locales) {
      for (const { path, value } of collectLeafStrings(CATALOGS[locale])) {
        expect(value.trim().length, `${locale}.${path} is empty`).toBeGreaterThan(0);
      }
    }
  });

  test("ICU placeholders ({name}) match en on every leaf in every locale", () => {
    const enLeaves = new Map(collectLeafStrings(en).map((e) => [e.path, e.value]));
    const placeholderRe = /\{([a-zA-Z0-9_]+)\}/g;

    for (const locale of routing.locales) {
      const leaves = new Map(collectLeafStrings(CATALOGS[locale]).map((e) => [e.path, e.value]));
      for (const [path, enVal] of enLeaves.entries()) {
        const value = leaves.get(path) ?? "";
        const enVars = [...enVal.matchAll(placeholderRe)].map((m) => m[1]).sort();
        const vars = [...value.matchAll(placeholderRe)].map((m) => m[1]).sort();
        expect(vars, `ICU placeholder mismatch at ${locale}.${path}`).toEqual(enVars);
      }
    }
  });

  test("legal namespace has every privacy section in every locale", () => {
    // Legal copy is the one place a silent fallback to en is a compliance problem.
    const enPrivacy = (en as { legal: { privacy: Record<string, string> } }).legal.privacy;
    for (const locale of routing.locales) {
      const privacy = (CATALOGS[locale] as { legal: { privacy: Record<string, string> } }).legal
        .privacy;
      expect(Object.keys(privacy).sort(), locale).toEqual(Object.keys(enPrivacy).sort());
      for (const [key, value] of Object.entries(privacy)) {
        expect(value.trim().length, `${locale}.legal.privacy.${key}`).toBeGreaterThan(0);
      }
    }
  });
});

describe("brandForLocale", () => {
  test("returns Chinese brand metadata for zh-CN and fallback locales", () => {
    const zh = brandForLocale("zh-CN");
    expect(zh.productName).toBe(PRODUCT_NAME);
    expect(zh.ogLocale).toBe("zh_CN");
    expect(zh.documentTitleTemplate).toContain(PRODUCT_NAME);
  });

  test("returns English brand metadata for en", () => {
    const enBrand = brandForLocale("en");
    expect(enBrand.productName).toBe(PRODUCT_NAME_EN);
    expect(enBrand.ogLocale).toBe("en_US");
    expect(enBrand.documentTitleTemplate).toContain(PRODUCT_NAME_EN);
  });
});

describe("helper namespaces", () => {
  /**
   * These helpers take a translator and resolve keys relative to the *parent*
   * namespace (`workbench.profile`, `workbench.resume.photo`). A caller passing a
   * narrower `t` (e.g. `workbench.profile.parse`) resolves to a key that does not
   * exist and next-intl only logs MISSING_MESSAGE at runtime — the key-tree test
   * above cannot see that mistake, so probe the helpers directly.
   */
  function missingKeysUnder(namespace: string, keys: string[]): string[] {
    const root = (zhCN as Record<string, unknown>).workbench as Record<string, unknown>;
    let node: unknown = root;
    for (const part of namespace.split(".")) {
      node = (node as Record<string, unknown>)?.[part];
    }
    const missing: string[] = [];
    for (const key of keys) {
      let leaf: unknown = node;
      for (const part of key.split(".")) {
        leaf =
          leaf && typeof leaf === "object"
            ? (leaf as Record<string, unknown>)[part]
            : undefined;
      }
      if (typeof leaf !== "string") missing.push(`${namespace}.${key}`);
    }
    return missing;
  }

  test("workflow steps resolve under workbench.profile", () => {
    const asked: string[] = [];
    const probe = (key: string) => {
      asked.push(key);
      return key;
    };
    computeWorkflowSteps(
      null,
      { hasElevatePreview: false, hasExported: false, currentStep: "review", uploadComplete: false },
      probe,
    );
    expect(asked.length).toBeGreaterThan(0);
    expect(missingKeysUnder("profile", asked)).toEqual([]);
  });

  test("parse progress resolves under workbench.profile", () => {
    const asked: string[] = [];
    parseProgressState("failed", (key) => {
      asked.push(key);
      return key;
    });
    expect(asked.length).toBeGreaterThan(0);
    expect(missingKeysUnder("profile", asked)).toEqual([]);
  });

  test("coach empty-profile CTA and photo errors exist", () => {
    expect(missingKeysUnder("coach", ["goUpload"])).toEqual([]);
    expect(
      missingKeysUnder("resume.photo", ["fileSizeError", "fileTypeError"]),
    ).toEqual([]);
  });
});

describe("locale-aware helpers", () => {
  test("userFacingApiError maps known error codes in both zh-CN and en", () => {
    const err = new ApiError(401, { code: "invalid_credentials", message: "Invalid credentials" });
    expect(userFacingApiError(err, undefined, "zh-CN")).toBe("邮箱或密码不正确，请重新输入。");
    expect(userFacingApiError(err, undefined, "en")).toBe(
      "Incorrect email or password. Please try again.",
    );
  });

  test("every UI locale maps the same error codes, statuses and copy keys", () => {
    const expectedCodes = Object.keys(CODE_MESSAGES["zh-CN"]).sort();
    const expectedStatuses = Object.keys(STATUS_MESSAGES["zh-CN"]).sort();
    const expectedCopy = Object.keys(ERROR_COPY["zh-CN"]).sort();
    for (const locale of UI_LOCALES) {
      expect(Object.keys(CODE_MESSAGES[locale]).sort(), `${locale} codes`).toEqual(expectedCodes);
      expect(Object.keys(STATUS_MESSAGES[locale]).sort(), `${locale} statuses`).toEqual(
        expectedStatuses,
      );
      expect(Object.keys(ERROR_COPY[locale]).sort(), `${locale} copy`).toEqual(expectedCopy);
    }
  });

  test("userFacingApiError uses the caller's locale, not Chinese or English", () => {
    const err = new ApiError(401, { code: "invalid_credentials", message: "Invalid credentials" });
    expect(userFacingApiError(err, undefined, "ja")).toBe(CODE_MESSAGES.ja.invalid_credentials);
    expect(userFacingApiError(err, undefined, "de")).toBe(CODE_MESSAGES.de.invalid_credentials);
    expect(userFacingApiError(err, undefined, "zh-TW")).toBe(
      "電子郵件或密碼不正確，請重新輸入。",
    );
  });

  test("an unknown code falls back to that locale's generic copy", () => {
    const err = new ApiError(400, { code: "not_a_real_code", message: "https://internal/x" });
    expect(userFacingApiError(err, undefined, "fr")).toBe(ERROR_COPY.fr.generic);
  });

  test("HTTP status fallbacks are localized", () => {
    const forbidden = new ApiError(403, { message: "https://internal.example/forbidden" });
    expect(userFacingApiError(forbidden, undefined, "es")).toBe(STATUS_MESSAGES.es[403]);
    const throttled = new ApiError(429, { message: "https://internal.example/rate" });
    expect(userFacingApiError(throttled, undefined, "ko")).toBe(STATUS_MESSAGES.ko[429]);
  });

  test("datetime helpers accept optional locale without breaking default formatting", () => {    expect(formatDateTime(null)).toBe("—");
    expect(formatDateTime("2026-11-29T10:20:30Z", "en")).toMatch(
      /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/,
    );
    expect(formatShortDateTime("2026-11-29T10:20:30Z", "en").length).toBeGreaterThan(0);
    expect(formatNumber(12345, "en")).toBe("12,345");
  });
});
