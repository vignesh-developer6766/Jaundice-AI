"""Educational AI Health Information Assistant service with strict safety guardrails (Module 9)."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any
import urllib.error
import urllib.request

from backend.app.schemas.assistant_schema import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantStatusResponse,
)

logger = logging.getLogger("jaundice_ai.assistant")

ASSISTANT_DISCLAIMER = (
    "Educational biomarker & ML information only. Does NOT diagnose disease, interpret "
    "individual clinical laboratory reference intervals, prescribe medication, or replace a "
    "licensed physician."
)

# Requests asking for diagnosis, prescriptions, or treatment advice are safely refused.
_UNSAFE_INTENT_PATTERN = re.compile(
    r"\b("
    r"prescribe|prescription|dosage|dose|medication|medicine|drug|tablet|pill|"
    r"treat\s+my|treatment\s+plan|cure|diagnose\s+me|do\s+i\s+have|"
    r"confirm\s+jaundice|am\s+i\s+dying|am\s+i\s+healthy"
    r")\b",
    re.IGNORECASE,
)

EDUCATIONAL_TOPICS: dict[str, dict[str, Any]] = {
    "total_bilirubin": {
        "keywords": ("total bilirubin", "bilirubin", "tb", "jaundice", "hyperbilirubinemia"),
        "title": "Total Bilirubin (TB)",
        "summary": (
            "Total Bilirubin (measured in mg/dL in ILPD) reflects combined conjugated (direct) "
            "and unconjugated (indirect) bilirubin circulating in blood—yellow breakdown pigments "
            "from hemoglobin processed by the liver. Elevated bilirubin can be associated with "
            "visible scleral/skin yellowing (jaundice), though only a clinician with facility "
            "reference ranges can interpret a lab result."
        ),
    },
    "direct_bilirubin": {
        "keywords": ("direct bilirubin", "conjugated", "db"),
        "title": "Direct Bilirubin (DB)",
        "summary": (
            "Direct Bilirubin (mg/dL) represents water-soluble bilirubin conjugated by liver cells "
            "for excretion in bile. Clinicians examine Direct vs. Total Bilirubin ratios alongside "
            "imaging and history to evaluate hepatocellular vs. cholestatic patterns."
        ),
    },
    "alkaline_phosphatase": {
        "keywords": ("alkaline phosphatase", "alkphos", "alp"),
        "title": "Alkaline Phosphatase (Alkphos / ALP)",
        "summary": (
            "Alkaline Phosphatase (IU/L in ILPD) is an enzyme found in bile duct epithelium, "
            "liver, bone, and other tissues. Elevated ALP is often interpreted alongside GGT, "
            "bilirubin, and clinical history."
        ),
    },
    "sgpt_alt": {
        "keywords": ("sgpt", "alt", "alanine"),
        "title": "ALT / SGPT",
        "summary": (
            "Alanine Aminotransferase (ALT / SGPT, in IU/L) is an enzyme concentrated inside "
            "hepatocytes (liver cells). Increases can reflect hepatocellular stress or injury "
            "from diverse causes evaluated by a physician."
        ),
    },
    "sgot_ast": {
        "keywords": ("sgot", "ast", "aspartate"),
        "title": "AST / SGOT",
        "summary": (
            "Aspartate Aminotransferase (AST / SGOT, in IU/L) is present in liver, cardiac, "
            "skeletal muscle, and red blood cells. Clinicians commonly review AST alongside ALT "
            "and patient history rather than in isolation."
        ),
    },
    "proteins_albumin_ag": {
        "keywords": ("total protein", "albumin", "alb", "a/g", "ag ratio", "globulin", "tp"),
        "title": "Total Proteins (TP), Albumin (ALB) & A/G Ratio",
        "summary": (
            "Total Proteins (g/dL) measure combined albumin and globulins; Albumin (g/dL) is "
            "synthesized by the liver and supports oncotic pressure and transport. The A/G Ratio "
            "compares albumin to non-albumin (globulin) proteins."
        ),
    },
    "ml_and_shap": {
        "keywords": (
            "selector", "shap", "ensemble", "model", "probability", "random forest",
            "xgboost", "logistic regression", "sclera", "eye",
        ),
        "title": "Jaundice AI Experimental ML, SHAP & Sclera Scope",
        "summary": (
            "Selector 1 vs Selector 2 reflects experimental group membership trained on the 570-row "
            "deduplicated UCI ILPD dataset—it is NOT a medical diagnosis, clinical jaundice severity "
            "grade, or individual mortality score. SHAP values quantify how each input shifted the "
            "model's mathematical probability from the training baseline without proving causation."
        ),
    },
}


def _resolve_llm_config() -> tuple[str, str, str]:
    provider = os.getenv("LLM_PROVIDER", "none").strip().lower() or "none"
    api_key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()
    return provider, api_key, model


def is_llm_configured() -> tuple[bool, str]:
    provider, api_key, _ = _resolve_llm_config()
    if provider in ("openai", "gemini") and len(api_key) >= 10:
        return True, provider
    return False, provider


def _match_educational_topics(message: str) -> list[str]:
    lowered = message.lower()
    matched: list[str] = []
    for key, spec in EDUCATIONAL_TOPICS.items():
        if any(kw in lowered for kw in spec["keywords"]):
            matched.append(key)
    return matched


def _call_configured_llm(message: str, session_summary: str | None) -> str | None:
    provider, api_key, model = _resolve_llm_config()
    if not api_key or provider not in ("openai", "gemini"):
        return None

    system_prompt = (
        "You are an educational healthcare AI terminology assistant inside the Jaundice AI "
        "research platform. Explain liver function biomarkers (TB, DB, ALP, ALT/SGPT, AST/SGOT, "
        "TP, ALB, A/G Ratio) and ML/SHAP concepts clearly in simple English. NEVER diagnose a "
        "patient, NEVER prescribe or suggest medication/treatments, NEVER invent lab reference "
        "ranges, and always note results are non-diagnostic."
    )
    user_prompt = message if not session_summary else f"{message}\n\nSession note: {session_summary}"

    try:
        if provider == "openai":
            target_model = model or "gpt-4o-mini"
            req_body = json.dumps({
                "model": target_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
                "max_tokens": 350,
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=req_body,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return str(data["choices"][0]["message"]["content"]).strip()

        if provider == "gemini":
            target_model = model or "gemini-2.0-flash"
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{target_model}:generateContent?key={api_key}"
            )
            req_body = json.dumps({
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"parts": [{"text": user_prompt}]}],
            }).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=req_body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return str(data["candidates"][0]["content"]["parts"][0]["text"]).strip()
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
        logger.warning("Configured LLM request failed; falling back to verified glossary.")
        return None
    return None


class HealthAssistantService:
    """Provides guarded educational explanations over LFT biomarkers & ML outputs."""

    @staticmethod
    def status() -> AssistantStatusResponse:
        configured, provider = is_llm_configured()
        return AssistantStatusResponse(
            llm_configured=configured,
            provider=provider,
            supported_topics=[spec["title"] for spec in EDUCATIONAL_TOPICS.values()],
            disclaimer=ASSISTANT_DISCLAIMER,
        )

    @staticmethod
    def respond(payload: AssistantChatRequest) -> AssistantChatResponse:
        configured, provider = is_llm_configured()

        if _UNSAFE_INTENT_PATTERN.search(payload.message):
            return AssistantChatResponse(
                reply=(
                    "I cannot diagnose medical conditions, confirm jaundice status, or prescribe "
                    "medications or treatments. This platform provides experimental ILPD ML outputs "
                    "and general biomarker terminology only. Please consult a qualified physician "
                    "with your laboratory report for clinical evaluation."
                ),
                mode="safety_guardrail",
                llm_configured=configured,
                provider=provider,
                safety_refusal=True,
                matched_topics=[],
                disclaimer=ASSISTANT_DISCLAIMER,
            )

        matched_keys = _match_educational_topics(payload.message)
        matched_titles = [EDUCATIONAL_TOPICS[k]["title"] for k in matched_keys]

        if configured:
            llm_reply = _call_configured_llm(
                payload.message,
                payload.session_summary if payload.include_session_context else None,
            )
            if llm_reply:
                return AssistantChatResponse(
                    reply=llm_reply,
                    mode=f"llm_provider:{provider}",
                    llm_configured=True,
                    provider=provider,
                    safety_refusal=False,
                    matched_topics=matched_titles,
                    disclaimer=ASSISTANT_DISCLAIMER,
                )

        if matched_keys:
            sections = [
                f"**{EDUCATIONAL_TOPICS[k]['title']}:** {EDUCATIONAL_TOPICS[k]['summary']}"
                for k in matched_keys
            ]
            reply_text = "\n\n".join(sections)
        else:
            reply_text = (
                "No external LLM API key is currently configured on the backend, so I am "
                "answering using Jaundice AI's verified biomarker glossary. Try asking about "
                "Total Bilirubin (TB), Direct Bilirubin (DB), Alkaline Phosphatase (ALP), "
                "ALT/SGPT, AST/SGOT, Albumin, A/G Ratio, ILPD Selector classes, or SHAP values."
            )

        return AssistantChatResponse(
            reply=reply_text,
            mode="verified_glossary_fallback",
            llm_configured=configured,
            provider=provider,
            safety_refusal=False,
            matched_topics=matched_titles,
            disclaimer=ASSISTANT_DISCLAIMER,
        )
