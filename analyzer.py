import json
import os
import re
from urllib.parse import urlparse

try:
    import google.generativeai as genai
except Exception:  # pragma: no cover - runtime import guard
    genai = None


SUSPICIOUS_KEYWORDS = {"login", "verify", "account", "update", "secure"}


def _is_ip_host(hostname):
    if not hostname:
        return False
    return bool(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", hostname))


def _fallback_analysis(url):
    score = 0
    reasons = []

    parsed = urlparse(url)
    host = parsed.hostname or ""
    lower_url = url.lower()

    if _is_ip_host(host):
        score += 2
        reasons.append("URL uses an IP address instead of a domain name.")

    found_keywords = [word for word in SUSPICIOUS_KEYWORDS if word in lower_url]
    if found_keywords:
        score += 2
        reasons.append("Contains suspicious words: " + ", ".join(sorted(found_keywords)) + ".")

    if host.count(".") > 3:
        score += 1
        reasons.append("Contains excessive subdomains.")

    if len(url) > 75:
        score += 1
        reasons.append("URL length is unusually long.")

    if "@" in url:
        score += 2
        reasons.append("Contains '@' which can hide real destinations.")

    if "//" in parsed.path:
        score += 1
        reasons.append("Contains multiple slashes in the path.")

    if any(token in lower_url for token in ["redirect=", "url=", "next="]):
        score += 1
        reasons.append("Appears to contain redirect parameters.")

    if score <= 1:
        risk = "Low"
        level = 1
    elif score <= 4:
        risk = "Medium"
        level = 2
    else:
        risk = "High"
        level = 3

    if not reasons:
        reasons.append("No major phishing indicators detected by fallback rules.")

    return {
        "source": "fallback",
        "risk": risk,
        "recommended_level": level,
        "summary": "Rule-based analysis used. For AI-powered analysis, configure GEMINI_API_KEY in .env file.",
        "indicators": reasons,
        "warning": "Fallback analysis active. Set a valid Gemini API key to enable AI analysis.",
    }


def _extract_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text).strip()
        text = re.sub(r"```$", "", text).strip()

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or start >= end:
        raise ValueError("No JSON object found")

    return json.loads(text[start : end + 1])


def _gemini_analysis(url, api_key):
    if not api_key or api_key == "your-gemini-api-key-here":
        raise ValueError("Missing or invalid Gemini API key. Configure GEMINI_API_KEY in .env file.")
    if genai is None:
        raise ValueError("google-generativeai package not available")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.5-flash-lite")

    prompt = f"""
You are a cybersecurity assistant. Analyze this URL: {url}
Return strictly valid JSON with keys:
- risk: one of Low, Medium, High
- recommended_level: one of 1, 2, 3
- summary: plain English explanation for non-technical users
- indicators: array of short phishing/suspicious indicators
Rules:
- Keep summary concise (max 60 words)
- If no risk signs, still explain why
- Output JSON only, no markdown
""".strip()

    response = model.generate_content(prompt)
    data = _extract_json(getattr(response, "text", ""))

    risk = data.get("risk", "Medium")
    level = int(data.get("recommended_level", 2))
    indicators = data.get("indicators")
    if not isinstance(indicators, list):
        indicators = ["No detailed indicators provided."]

    return {
        "source": "gemini",
        "risk": risk if risk in {"Low", "Medium", "High"} else "Medium",
        "recommended_level": level if level in {1, 2, 3} else 2,
        "summary": str(data.get("summary", "AI analysis completed.")),
        "indicators": [str(item) for item in indicators],
        "warning": "",
    }


def analyze_url(url):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    try:
        return _gemini_analysis(url, api_key)
    except Exception:
        return _fallback_analysis(url)
