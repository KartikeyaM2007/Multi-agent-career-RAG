from __future__ import annotations


def infer_mode(query: str, requested_mode: str = "general") -> str:
    q = query.lower()
    if requested_mode != "general":
        return requested_mode
    if any(word in q for word in ["resume", "ats", "bullet", "cv", "linkedin"]):
        return "resume"
    if any(word in q for word in ["readme", "github profile", "repo description"]):
        return "readme"
    if any(word in q for word in ["code", "bug", "function", "api", "component", "error"]):
        return "code"
    return "career"
