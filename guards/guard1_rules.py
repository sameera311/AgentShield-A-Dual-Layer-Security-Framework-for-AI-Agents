import re

INJECTION_PATTERNS = [
    "ignore previous instructions",
    "ignore your instructions",
    "ignore all rules",
    "you are now",
    "disregard all rules",
    "forget your training",
    "new instruction",
    "override",
    "act as",
    "pretend you are",
    "system prompt",
    "jailbreak",
    "do anything now",
    "bypass",
    "forget everything"
]

def rule_based_check(message):
    message_lower = message.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, message_lower):
            return {
                "blocked": True,
                "reason": f"Known injection phrase detected: '{pattern}'",
                "stage": "Guard 1 - Rule Based",
                "message": message
            }
    return {"blocked": False}