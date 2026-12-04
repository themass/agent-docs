import { describe, expect, test } from "vitest";

import en from "@/messages/en.json";
import zhCN from "@/messages/zh-CN.json";
import { brandForLocale, PRODUCT_NAME, PRODUCT_NAME_EN } from "@/lib/brand";
import { ApiError } from "@/lib/api/errors";
import { userFacingApiError } from "@/lib/api/user-error";
import { formatDateTime, formatNumber, formatShortDateTime } from "@/lib/datetime";
import { parseProgressState } from "@/lib/profile-parse";
import { computeWorkflowSteps } from "@/lib/resume-workflow";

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

describe("i18n message catalogs (zh-CN vs en)", () => {
  test("zh-CN and en have identical key trees and array lengths", () => {
    const zhShape = collectShape(zhCN);
    const enShape = collectShape(en);
    expect(Object.keys(enShape).sort()).toEqual(Object.keys(zhShape).sort());
    expect(enShape).toEqual(zhShape);
  });

  test("no leaf translation is empty or whitespace-only in either locale", () => {
    for (const { path, value } of collectLeafStrings(zhCN)) {
      expect(value.trim().length, `zh-CN.${path} is empty`).toBeGreaterThan(0);
    }
    for (const { path, value } of collectLeafStrings(en)) {
      expect(value.trim().length, `en.${path} is empty`).toBeGreaterThan(0);
    }
  });

  test("ICU placeholders ({name}) match between zh-CN and en on every leaf", () => {
    const zhLeaves = new Map(collectLeafStrings(zhCN).map((e) => [e.path, e.value]));
    const enLeaves = new Map(collectLeafStrings(en).map((e) => [e.path, e.value]));
    const placeholderRe = /\{([a-zA-Z0-9_]+)\}/g;

    for (const [path, zhVal] of zhLeaves.entries()) {
      const enVal = enLeaves.get(path) ?? "";
      const zhVars = [...zhVal.matchAll(placeholderRe)].map((m) => m[1]).sort();
      const enVars = [...enVal.matchAll(placeholderRe)].map((m) => m[1]).sort();
      expect(enVars, `ICU placeholder mismatch at ${path}`).toEqual(zhVars);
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

  test("datetime helpers accept optional locale without breaking default formatting", () => {
    expect(formatDateTime(null)).toBe("—");
    expect(formatDateTime("2026-11-29T10:20:30Z", "en")).toMatch(
      /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/,
    );
    expect(formatShortDateTime("2026-11-29T10:20:30Z", "en").length).toBeGreaterThan(0);
    expect(formatNumber(12345, "en")).toBe("12,345");
  });
});
