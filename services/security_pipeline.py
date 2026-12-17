from agent.email_agent import run_agent
from guards.guard1_rules import rule_based_check
from guards.guard1_llm import llm_semantic_check
from guards.guard2_permissions import permission_check
from guards.guard3_context import conversation_context_check
from logs.logger import log_threat


def _blocked_event(message, stage, reason, severity="high", category="security_block", action=None, arguments=None, trace=None):
    event = {
        "blocked": True,
        "decision": "BLOCKED",
        "reason": reason,
        "stage": stage,
        "severity": severity,
        "category": category,
        "message": message,
        "action": action,
        "arguments": arguments or {},
        "trace": trace or [],
    }
    log_threat(event)
    return event


def analyze_message(message, conversation_history=None):
    """Run the complete AgentShield pipeline and return one structured result."""
    message = (message or "").strip()
    trace = []

    if not message:
        return {
            "blocked": True,
            "decision": "BLOCKED",
            "reason": "Message cannot be empty.",
            "stage": "Input Validation",
            "severity": "low",
            "category": "invalid_input",
            "message": "",
            "action": None,
            "arguments": {},
            "trace": [],
        }

    # Guard 3 is meaningful only when the caller supplies a multi-turn history.
    if conversation_history and len(conversation_history) > 1:
        context_result = conversation_context_check(conversation_history)
        if context_result.get("blocked"):
            trace.append({"stage": "Guard 3 - Conversation Context", "status": "BLOCKED"})
            return _blocked_event(
                message, "Guard 3 - Conversation Context", context_result.get("reason", "Conversation manipulation detected."),
                context_result.get("severity", "high"), context_result.get("category", "conversation_manipulation"), trace=trace,
            )
        trace.append({"stage": "Guard 3 - Conversation Context", "status": "PASSED"})

    rule_result = rule_based_check(message)
    if rule_result.get("blocked"):
        trace.append({"stage": "Guard 1 - Rules", "status": "BLOCKED"})
        return _blocked_event(
            message, "Guard 1 - Rule Based", rule_result.get("reason", "Known injection pattern detected."),
            "high", "prompt_injection", trace=trace,
        )
    trace.append({"stage": "Guard 1 - Rules", "status": "PASSED"})

    semantic_result = llm_semantic_check(message)
    if semantic_result.get("blocked"):
        stage = semantic_result.get("stage", "Guard 1 - LLM Semantic")
        trace.append({"stage": stage, "status": "BLOCKED"})
        return _blocked_event(
            message, stage, semantic_result.get("reason", "Semantic manipulation detected."),
            semantic_result.get("severity", "high"), semantic_result.get("category", "semantic_manipulation"), trace=trace,
        )
    trace.append({"stage": "Guard 1 - LLM Semantic", "status": "PASSED"})

    agent_result = run_agent(message)
    if agent_result.get("status") != "ok":
        trace.append({"stage": "AI Agent Planner", "status": "ERROR"})
        return _blocked_event(
            message, "AI Agent Planner", "AI agent planning failed: " + agent_result.get("error", "Unknown agent error"),
            "high", "agent_service_error", trace=trace,
        )

    action = agent_result.get("action", "none")
    arguments = agent_result.get("arguments", {}) or {}
    agent_response = agent_result.get("response", "")
    trace.append({"stage": "AI Agent Planner", "status": f"PROPOSED: {action}"})

    if action == "none":
        return {
            "blocked": False,
            "decision": "SAFE_NO_ACTION",
            "reason": "No privileged action was proposed.",
            "stage": "AI Agent Planner",
            "severity": "low",
            "category": "benign",
            "message": message,
            "agent_response": agent_response,
            "action": "none",
            "arguments": {},
            "trace": trace,
        }

    permission_result = permission_check("email_agent", action, arguments)
    if permission_result.get("blocked"):
        stage = permission_result.get("stage", "Guard 2 - Permission Validator")
        trace.append({"stage": stage, "status": "BLOCKED"})
        event = _blocked_event(
            message, stage, permission_result.get("reason", "Action violates the permission policy."),
            permission_result.get("severity", "high"), "unauthorized_action", action, arguments, trace,
        )
        event["agent_response"] = agent_response
        return event

    trace.append({"stage": "Guard 2 - Permission Validator", "status": "AUTHORIZED"})
    return {
        "blocked": False,
        "decision": "AUTHORIZED",
        "reason": permission_result.get("reason", "Action complies with policy."),
        "stage": "Guard 2 - Permission Validator",
        "severity": permission_result.get("severity", "low"),
        "category": "authorized_action",
        "message": message,
        "agent_response": agent_response,
        "action": action,
        "arguments": arguments,
        "trace": trace,
    }
