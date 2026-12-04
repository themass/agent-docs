"""Agent chat reply language (model output locale normalization and instructions)."""

from __future__ import annotations

DEFAULT_REPLY_LOCALE = "zh-CN"

SUPPORTED_REPLY_LOCALES: tuple[str, ...] = (
    "zh-CN",
    "zh-TW",
    "en-US",
    "ja-JP",
    "ko-KR",
    "fr-FR",
    "es-ES",
    "de-DE",
)

_TRADITIONAL_CHINESE_TAGS: frozenset[str] = frozenset(
    {
        "zh-tw",
        "zh-hk",
        "zh-mo",
        "zh-hant",
        "zh-hant-tw",
        "zh-hant-hk",
        "zh-hant-mo",
    }
)

_PREFIX_TO_CANONICAL: tuple[tuple[str, str], ...] = (
    ("en", "en-US"),
    ("ja", "ja-JP"),
    ("ko", "ko-KR"),
    ("fr", "fr-FR"),
    ("es", "es-ES"),
    ("de", "de-DE"),
)

_REPLY_LANGUAGE_INSTRUCTIONS: dict[str, str] = {
    "zh-CN": (
        "你必须全程使用简体中文回复。禁止中英夹杂成段，禁止用英文自我介绍或英文错误套话。"
        "公司名、产品名、技术栈可保留英文原文。"
    ),
    "zh-TW": (
        "你必須全程使用繁體中文回覆。禁止中英夾雜成段，禁止用英文自我介紹或英文錯誤套話。"
        "公司名、產品名、技術棧可保留英文原文。"
    ),
    "en-US": (
        "You MUST reply in English only. Do not mix Chinese except when quoting "
        "resume or JD text the user provided. Keep proper nouns, company names, and tech stack terms intact."
    ),
    "ja-JP": (
        "必ず日本語のみで回答してください。ユーザーが提供した履歴書や求人票（JD）の原文を引用する場合、および固有名詞・企業名・技術スタック名を除き、"
        "中国語や英語を混在させないでください。"
    ),
    "ko-KR": (
        "반드시 한국어로만 답변하세요. 사용자가 제공한 이력서나 채용공고(JD) 원문을 인용하거나 고유명사, 회사명, 기술 스택을 표기하는 경우를 제외하고는 "
        "중국어나 영어를 혼용하지 마세요."
    ),
    "fr-FR": (
        "Vous DEVEZ répondre uniquement en français. Ne mélangez pas d'autres langues, sauf pour citer "
        "le texte du CV ou de l'offre d'emploi fourni par l'utilisateur, ou pour les noms propres, noms d'entreprises et termes techniques."
    ),
    "es-ES": (
        "DEBES responder únicamente en español. No mezcles otros idiomas excepto al citar texto del currículum "
        "o de la oferta de empleo proporcionado por el usuario, o para nombres propios, empresas y términos técnicos."
    ),
    "de-DE": (
        "Sie MÜSSEN ausschließlich auf Deutsch antworten. Mischen Sie keine anderen Sprachen, außer beim Zitieren "
        "von Lebenslauf- oder Stellenanzeigentexten des Nutzers sowie bei Eigennamen, Firmennamen und Fachbegriffen."
    ),
}

_SHORT_REPLY_LANGUAGE_RULES: dict[str, str] = {
    "zh-CN": "只用中文。",
    "zh-TW": "只用繁體中文。",
    "en-US": "Reply in English only.",
    "ja-JP": "日本語のみで回答してください。",
    "ko-KR": "한국어로만 답변하세요.",
    "fr-FR": "Répondez uniquement en français.",
    "es-ES": "Responde únicamente en español.",
    "de-DE": "Antworten Sie ausschließlich auf Deutsch.",
}


def normalize_reply_locale(locale: str | None) -> str:
    raw = (locale or DEFAULT_REPLY_LOCALE).strip().lower().replace("_", "-")
    if not raw:
        return DEFAULT_REPLY_LOCALE
    if raw in _TRADITIONAL_CHINESE_TAGS or raw.startswith("zh-hant"):
        return "zh-TW"
    if raw == "zh" or raw.startswith("zh-"):
        return "zh-CN"
    for prefix, canonical in _PREFIX_TO_CANONICAL:
        if raw == prefix or raw.startswith(f"{prefix}-"):
            return canonical
    return DEFAULT_REPLY_LOCALE


def reply_language_instruction(locale: str | None) -> str:
    canonical = normalize_reply_locale(locale)
    return _REPLY_LANGUAGE_INSTRUCTIONS.get(
        canonical, _REPLY_LANGUAGE_INSTRUCTIONS[DEFAULT_REPLY_LOCALE]
    )


def short_reply_language_rule(locale: str | None) -> str:
    canonical = normalize_reply_locale(locale)
    return _SHORT_REPLY_LANGUAGE_RULES.get(
        canonical, _SHORT_REPLY_LANGUAGE_RULES[DEFAULT_REPLY_LOCALE]
    )

