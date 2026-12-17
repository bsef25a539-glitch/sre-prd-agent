import re
from dataclasses import dataclass, field
from typing import List


@dataclass
class RequirementReport:
    req_id: str
    text: str
    status: str
    score: int
    checks_passed: List[str] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


VAGUE_WORDS = [
    "fast", "quick", "scalable", "reliable", "user-friendly", "seamless",
    "high availability", "as soon as possible", "asap", "etc.", "and so on",
    "robust", "secure", "efficient", "good", "better", "easily", "sometimes"
]

MEASURABLE_PATTERNS = [
    r"\b\d+(\.\d+)?\s*%\b",
    r"\b\d+(\.\d+)?\s*(ms|s|sec|secs|min|mins|m|h|hr|hrs)\b",
    r"\b\d[\d,]*\s*(req/s|rps|qps|tps|users|requests|mb|gb|tb)\b",
    r"\b(p50|p90|p95|p99)\b",
]

SRE_RELIABILITY_KEYWORDS = [
    "timeout", "retry", "retries", "backoff", "fallback", "circuit breaker",
    "idempotent", "idempotency", "failover", "rollback", "alert", "alerts",
    "metric", "metrics", "log", "logs", "trace", "tracing", "slo", "sli",
    "error rate", "dead letter", "dlq", "rate limit", "throttling"
]


def extract_requirements(prd_text: str) -> List[str]:
    raw_lines = [line.strip() for line in prd_text.splitlines() if line.strip()]
    requirements: List[str] = []

    for line in raw_lines:
        if line.startswith("#") and len(line.split()) <= 6:
            continue
        cleaned = re.sub(r"^(\d+[\.)]|[-*•])\s*", "", line).strip()
        parts = re.split(r"(?<=[.!?])\s+", cleaned)
        for part in parts:
            stmt = part.strip()
            if len(stmt) >= 12:
                requirements.append(stmt)

    return requirements


def analyze_requirement(index: int, req_text: str) -> RequirementReport:
    req_id = f"REQ-{index:03d}"
    lower = req_text.lower()
    score = 100

    checks_passed: List[str] = []
    issues: List[str] = []
    suggestions: List[str] = []

    found_vague = [w for w in VAGUE_WORDS if re.search(rf"\b{re.escape(w)}\b", lower)]
    if found_vague:
        score -= min(30, 15 * len(found_vague))
        issues.append(f"Vague/subjective terms found: {', '.join(found_vague)}")
        suggestions.append("Replace vague words with concrete, testable acceptance criteria.")
    else:
        checks_passed.append("No obvious vague buzzwords")

    has_metric = any(re.search(pat, lower) for pat in MEASURABLE_PATTERNS)
    if has_metric:
        checks_passed.append("Contains measurable metrics/thresholds")
    else:
        score -= 25
        issues.append("Missing measurable numbers/thresholds (e.g., latency ms, %, p99, RPS)")
        suggestions.append("Add quantitative targets (e.g., 'p99 latency < 200ms', '99.95% availability').")

    has_sre_aspect = any(kw in lower for kw in SRE_RELIABILITY_KEYWORDS)
    if has_sre_aspect:
        checks_passed.append("Includes SRE operational/failure/observability detail")
    else:
        score -= 20
        issues.append("No failure handling, retry/timeout, rollback, or monitoring/alerting specified")
        suggestions.append("Define failure behavior (timeouts/retries/fallbacks) and how it will be monitored/alerted.")

    testable_markers = ["must", "shall", "return", "within", "at most", "at least", "log", "alert", "reject", "retry"]
    if any(re.search(rf"\b{m}\b", lower) for m in testable_markers):
        checks_passed.append("Uses verifiable requirement phrasing")
    else:
        score -= 15
        issues.append("Unclear how a QA or SRE test would pass/fail this statement")
        suggestions.append("Rewrite with clear pass/fail conditions (e.g., 'System MUST return HTTP 429 when...').")

    score = max(0, score)
    status = "PASS (Testable)" if score >= 65 and not found_vague else "NEEDS WORK"

    return RequirementReport(
        req_id=req_id,
        text=req_text,
        status=status,
        score=score,
        checks_passed=checks_passed,
        issues=issues,
        suggestions=suggestions,
    )


def analyze_prd(prd_text: str) -> List[RequirementReport]:
    reqs = extract_requirements(prd_text)
    return [analyze_requirement(i + 1, r) for i, r in enumerate(reqs)]