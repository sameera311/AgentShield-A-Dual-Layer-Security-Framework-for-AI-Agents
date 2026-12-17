import json
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
LOG_FILE = BASE_DIR / "logs" / "threat_log.json"


def load_threats():
    try:
        with LOG_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def log_threat(threat_data):
    """Persist blocked/security-relevant events with enough metadata for the dashboard."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logs = load_threats()

    logs.append({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "blocked": threat_data.get("blocked", True),
        "decision": threat_data.get("decision", "BLOCKED"),
        "reason": threat_data.get("reason", "Unknown"),
        "guard": threat_data.get("stage", "Unknown"),
        "stage": threat_data.get("stage", "Unknown"),
        "severity": threat_data.get("severity", "medium"),
        "category": threat_data.get("category", "unknown"),
        "message": threat_data.get("message", ""),
        "action": threat_data.get("action"),
        "arguments": threat_data.get("arguments", {}),
        "trace": threat_data.get("trace", []),
    })

    with LOG_FILE.open("w", encoding="utf-8") as file:
        json.dump(logs, file, indent=2, ensure_ascii=False)
