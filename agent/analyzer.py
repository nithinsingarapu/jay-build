"""
Groq-powered analysis: build prompt, call API, parse and validate JSON.
Uses Pydantic for schema enforcement and safe defaults on validation failure.
"""

import json
import logging
from pathlib import Path

from groq import Groq

from config import (
    DEBUG_LOG,
    GROQ_API_KEY,
    GROQ_MODEL,
    GROQ_TEMPERATURE,
)
from agent.schema import BeautyMetrics, ProductReport, ReviewSource
from agent.searcher import ContextBundle

SYSTEM_INSTRUCTION = """You are an expert beauty product analyst specialising in skincare, haircare, and bodycare. You receive scraped web content from review sources and produce a structured, accurate, evidence-based analysis. Be honest — do not inflate scores. Return ONLY a raw JSON object matching the given schema. No markdown, no backticks, no explanation."""


# Compact schema description so the model returns one object, not the schema itself
_EXPECTED_JSON_SHAPE = """
Single JSON object with: product_name, brand, category ("Skincare"|"Haircare"|"Bodycare"|"Unknown"), subcategory, price_range, overall_score (0-10 float), sentiment ("positive"|"mixed"|"negative"), verdict (2-3 sentences), dermatologist_recommended (bool), suitable_skin_types (array of "Dry"|"Oily"|"Combination"|"Sensitive"|"Normal"|"All Skin Types"), key_ingredients (array), star_ingredients (array, subset of key_ingredients), metrics (object with ingredient_quality, efficacy, skin_compatibility, texture_scent, packaging, value_for_money; each 0-10 float), pros (array 3-5 strings), cons (array 2-4 strings), social_score (0-100 int), review_count (string), sources (array of {title, url, snippet}).
"""


def _build_user_prompt(product_name: str, context_bundle: ContextBundle) -> str:
    """Build the user prompt with product and scraped context."""
    return f"""
Product: {product_name}

Web research context (scraped from review sites):
---
{context_bundle.content or "(No content fetched — use your training knowledge.)"}
---

Analyse this beauty product based on the research context above.
Return exactly ONE JSON object (no array, no schema). Shape:{_EXPECTED_JSON_SHAPE}

Rules:
- One object only. No outer array. No $defs or schema.
- All score floats 0.0–10.0; social_score int 0–100.
- sentiment: "positive"|"mixed"|"negative". category: "Skincare"|"Haircare"|"Bodycare"|"Unknown".
- sources: use actual URLs from the context; each {{"title": "...", "url": "...", "snippet": "..."}}.
- Return ONLY the JSON object. No markdown, no backticks, no explanation.
"""


def _safe_default_report(product_name: str, context_urls: list[str]) -> ProductReport:
    """Build a minimal valid report when validation fails after retry."""
    sources = [
        ReviewSource(title="-", url=url, snippet="-")
        for url in (context_urls or ["https://example.com"])[:6]
    ]
    return ProductReport(
        product_name=product_name,
        brand="Unknown",
        category="Unknown",
        subcategory="-",
        price_range="-",
        overall_score=5.0,
        sentiment="mixed",
        verdict="Analysis could not be completed. Please try again or check your input.",
        dermatologist_recommended=False,
        suitable_skin_types=["All Skin Types"],
        key_ingredients=[],
        star_ingredients=[],
        metrics=BeautyMetrics(
            ingredient_quality=5.0,
            efficacy=5.0,
            skin_compatibility=5.0,
            texture_scent=5.0,
            packaging=5.0,
            value_for_money=5.0,
        ),
        pros=["-", "-", "-"],
        cons=["-", "-"],
        social_score=50,
        review_count="-",
        sources=sources[:6],
    )


def _parse_and_validate(
    raw: str, product_name: str, context_urls: list[str]
) -> tuple[ProductReport, str]:
    """
    Parse JSON and validate with Pydantic.
    Returns (report, status) where status is "ok", "parse_fail", or "validation_fail".
    """
    raw = raw.strip()
    # Strip markdown code block if present
    if raw.startswith("```"):
        lines = raw.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw = "\n".join(lines)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return _safe_default_report(product_name, context_urls), "parse_fail"
    # Groq sometimes returns a list (e.g. schema echo); take first dict that looks like a report
    if isinstance(data, list):
        found = None
        for item in data:
            if not isinstance(item, dict):
                continue
            # Skip schema-like objects (have $defs/properties at top level)
            if "$defs" in item or ("properties" in item and "required" in item and "product_name" not in item):
                continue
            if "product_name" in item or "verdict" in item:
                found = item
                break
        data = found if found is not None else (data[0] if data and isinstance(data[0], dict) and "product_name" in data[0] else data)
    if not isinstance(data, dict) or "product_name" not in data:
        return _safe_default_report(product_name, context_urls), "validation_fail"
    try:
        return ProductReport.model_validate(data), "ok"
    except Exception as e:
        Path(DEBUG_LOG).parent.mkdir(parents=True, exist_ok=True)
        with open(DEBUG_LOG, "a", encoding="utf-8") as f:
            f.write(f"ValidationError: {e}\nRaw response:\n{raw}\n\n")
        return _safe_default_report(product_name, context_urls), "validation_fail"


def _log_fallback(reason: str, detail: str = "") -> None:
    """Write why we fell back to safe default to debug.log."""
    Path(DEBUG_LOG).parent.mkdir(parents=True, exist_ok=True)
    with open(DEBUG_LOG, "a", encoding="utf-8") as f:
        f.write(f"Fallback: {reason}. {detail}\n\n")


def analyze_product(product_name: str, context_bundle: ContextBundle) -> ProductReport:
    """
    Call Groq with the context bundle, parse JSON, validate with Pydantic.
    On parse failure: retry once with a stricter prompt. On validation failure:
    log to debug.log and return safe defaults.
    """
    print("  [2/3] Analyze: checking API key…")
    if not GROQ_API_KEY:
        print("  [2/3] Analyze: ERROR — no GROQ_API_KEY in .env")
        _log_fallback("No GROQ_API_KEY", "Set GROQ_API_KEY in .env (see .env.example)")
        return _safe_default_report(
            product_name,
            context_bundle.urls,
        )
    print(f"  [2/3] Analyze: calling Groq (model={GROQ_MODEL})…")
    client = Groq(api_key=GROQ_API_KEY)
    user_prompt = _build_user_prompt(product_name, context_bundle)
    last_error: str = ""

    for attempt in range(2):
        try:
            if attempt > 0:
                print(f"  [2/3] Analyze: retry {attempt + 1}/2…")
            response = client.chat.completions.create(
                messages=[
                    {"role": "system", "content": SYSTEM_INSTRUCTION},
                    {"role": "user", "content": user_prompt},
                ],
                model=GROQ_MODEL,
                temperature=GROQ_TEMPERATURE,
                response_format={"type": "json_object"},
            )
            raw_response = (response.choices[0].message.content or "").strip()
            print(f"  [2/3] Analyze: response received ({len(raw_response)} chars)")
            if not raw_response:
                last_error = "Groq returned no content"
                print(f"  [2/3] Analyze: empty response")
                if attempt == 0:
                    user_prompt += "\n\nIMPORTANT: You must return ONLY valid JSON. No other text."
                continue
            print("  [2/3] Analyze: parsing JSON…")
            report, status = _parse_and_validate(
                raw_response, product_name, context_bundle.urls
            )
            print(f"  [2/3] Analyze: validation {status}")
            if status == "parse_fail" and attempt == 0:
                print("  [2/3] Analyze: JSON parse failed, will retry with stricter prompt")
                user_prompt += "\n\nIMPORTANT: You must return ONLY valid JSON. No markdown, no backticks, no explanation."
                continue
            if status == "validation_fail" and attempt == 0:
                print("  [2/3] Analyze: validation failed (see debug.log), will retry")
                user_prompt += "\n\nIMPORTANT: Return a single JSON object with real product data, not a schema. Include product_name, brand, verdict, metrics, pros, cons, sources."
                continue
            if status == "ok":
                print("  [2/3] Analyze: done — report ready")
                return report
        except Exception as e:
            last_error = str(e)
            print(f"  [2/3] Analyze: ERROR — {last_error[:120]}")
            # Don't log full traceback for expected API errors (quota, rate limit)
            if "429" in last_error or "quota" in last_error.lower() or "rate" in last_error.lower():
                logging.warning("Groq API quota/rate limit: %s", last_error[:200])
            else:
                logging.exception("Groq analyze_product failed")
            _log_fallback("Exception from Groq", last_error)
            return _safe_default_report(product_name, context_bundle.urls)

    print("  [2/3] Analyze: failed after 2 attempts (see debug.log)")
    _log_fallback("Analysis failed after 2 attempts (no valid response)", last_error)
    return _safe_default_report(product_name, context_bundle.urls)
