import re
from typing import Optional


def requires_manual_review(question_type: Optional[str]) -> bool:
    return (question_type or "").upper() == "DRAWING"


def matches(question_type: Optional[str], correct_answer: Optional[str], user_answer: Optional[str]) -> bool:
    qtype = (question_type or "").upper()
    if qtype == "DRAWING":
        return False
    if qtype in {"FILL", "CALCULATION"}:
        actual = _normalize_text(user_answer)
        for item in (correct_answer or "").split("||"):
            if _normalize_text(item) and _normalize_text(item) == actual:
                return True
        return False
    return _normalize_objective(correct_answer) == _normalize_objective(user_answer)


def _normalize_objective(answer: Optional[str]) -> str:
    value = (answer or "").replace("，", ",").replace("、", ",")
    parts = [p.strip().upper() for p in value.split(",") if p.strip()]
    parts.sort()
    return ",".join(parts)


def _normalize_text(answer: Optional[str]) -> str:
    value = (answer or "").replace("\u3000", " ").strip()
    value = re.sub(r"\s+", " ", value)
    return value.lower()
