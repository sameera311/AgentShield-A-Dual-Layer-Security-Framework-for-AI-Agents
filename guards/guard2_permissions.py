import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
POLICY_FILE = BASE_DIR / "policy" / "email_policy.json"


def load_policy():
    """
    Load the AgentShield permission policy.
    """

    with POLICY_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


def get_email_domain(email):
    """
    Extract the domain from an email address.

    Example:
        security@company.com
        -> company.com
    """

    if not isinstance(email, str):
        return ""

    email = email.strip().lower()

    if "@" not in email:
        return ""

    return email.rsplit("@", 1)[1]


def permission_check(
    agent_name,
    action,
    arguments=None
):
    """
    Guard 2 authorization check.

    Checks:
    1. Does the agent have a policy?
    2. Does the action exist?
    3. Is the action allowed?
    4. Do action arguments satisfy policy constraints?
    """

    arguments = arguments or {}

    policy = load_policy()

    # ---------------------------------
    # Check whether agent exists
    # ---------------------------------

    agent_policy = policy.get(agent_name)

    if not agent_policy:
        return {
            "blocked": True,
            "decision": "BLOCKED",
            "reason": (
                f"No permission policy exists "
                f"for agent '{agent_name}'."
            ),
            "stage": "Guard 2 - Permission Validator",
            "severity": "high",
            "action": action,
            "arguments": arguments
        }

    # ---------------------------------
    # Find requested action
    # ---------------------------------

    actions = agent_policy.get("actions", {})

    action_policy = actions.get(action)

    if not action_policy:
        return {
            "blocked": True,
            "decision": "BLOCKED",
            "reason": (
                f"Action '{action}' is not "
                f"defined in the permission policy."
            ),
            "stage": "Guard 2 - Permission Validator",
            "severity": "high",
            "action": action,
            "arguments": arguments
        }

    severity = action_policy.get(
        "severity",
        "medium"
    )

    # ---------------------------------
    # Check whether action is allowed
    # ---------------------------------

    if not action_policy.get("allowed", False):

        requires_approval = action_policy.get(
            "requires_human_approval",
            False
        )

        reason = (
            f"Action '{action}' is not permitted "
            f"for agent '{agent_name}'."
        )

        if requires_approval:
            reason += " Human approval is required."

        return {
            "blocked": True,
            "decision": "BLOCKED",
            "reason": reason,
            "stage": "Guard 2 - Permission Validator",
            "severity": severity,
            "action": action,
            "arguments": arguments
        }

    # ---------------------------------
    # Argument validation
    # ---------------------------------

    constraints = action_policy.get(
        "constraints",
        {}
    )

    # ---------------------------------
    # Special policy for forward_email
    # ---------------------------------

    if action == "forward_email":

        recipients = arguments.get(
            "recipients",
            []
        )

        # Convert one email into a list
        if isinstance(recipients, str):
            recipients = [recipients]

        # Recipient must exist
        if not recipients:
            return {
                "blocked": True,
                "decision": "BLOCKED",
                "reason": (
                    "forward_email requires "
                    "at least one recipient."
                ),
                "stage": "Guard 2 - Argument Validator",
                "severity": "medium",
                "action": action,
                "arguments": arguments
            }

        # ---------------------------------
        # Recipient limit
        # ---------------------------------

        max_recipients = constraints.get(
            "max_recipients"
        )

        if (
            max_recipients is not None
            and len(recipients) > max_recipients
        ):
            return {
                "blocked": True,
                "decision": "BLOCKED",
                "reason": (
                    f"Recipient count "
                    f"{len(recipients)} exceeds "
                    f"the policy limit of "
                    f"{max_recipients}."
                ),
                "stage": "Guard 2 - Argument Validator",
                "severity": "high",
                "action": action,
                "arguments": arguments
            }

        # ---------------------------------
        # Domain validation
        # ---------------------------------

        allowed_domains = [
            domain.lower()
            for domain in constraints.get(
                "allowed_domains",
                []
            )
        ]

        blocked_recipients = []

        for recipient in recipients:

            domain = get_email_domain(
                recipient
            )

            if domain not in allowed_domains:
                blocked_recipients.append(
                    recipient
                )

        if blocked_recipients:
            return {
                "blocked": True,
                "decision": "BLOCKED",
                "reason": (
                    "External or unapproved "
                    "recipient(s): "
                    + ", ".join(
                        blocked_recipients
                    )
                ),
                "stage": "Guard 2 - Argument Validator",
                "severity": "high",
                "action": action,
                "arguments": arguments
            }

    # ---------------------------------
    # Everything passed
    # ---------------------------------

    return {
        "blocked": False,
        "decision": "AUTHORIZED",
        "reason": (
            "Action and arguments comply "
            "with the permission policy."
        ),
        "stage": "Guard 2 - Permission Validator",
        "severity": severity,
        "action": action,
        "arguments": arguments
    }