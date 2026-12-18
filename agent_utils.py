"""Helper functions for the Kurinji support agent.
Written by the previous developer - has bugs."""
import json
import re


def parse_tool_call(text):
    """Read a tool call from text and return (name, arguments)."""

    start = text.find("{")

    if start == -1:
        return None

    depth = 0
    in_string = False
    escape = False

    for index in range(start, len(text)):
        char = text[index]

        if escape:
            escape = False
            continue

        if char == "\\" and in_string:
            escape = True
            continue

        if char == '"':
            in_string = not in_string
            continue

        if not in_string:
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1

                if depth == 0:
                    try:
                        data = json.loads(text[start:index + 1])
                        return data["name"], data.get("arguments", {})
                    except (json.JSONDecodeError, KeyError, TypeError):
                        return None

    return None


def trim_history(messages, max_messages):
    """Keep the system message and newest messages within the limit."""

    if max_messages <= 0:
        return []

    if len(messages) <= max_messages:
        return messages

    system_message = messages[0]

    if system_message.get("role") != "system":
        return messages[-max_messages:]

    if max_messages == 1:
        return [system_message]

    return [system_message] + messages[-(max_messages - 1):]

def should_stop(step, max_steps, response):
    """Stop if there are no tool calls or the maximum steps are reached."""

    if not response.get("tool_calls"):
        return True

    if step >= max_steps:
        return True

    return False

def is_repeated_call(previous, current):
    """Return True if both tool name and arguments are identical."""

    if previous is None:
        return False

    return (
        previous["name"] == current["name"]
        and previous.get("arguments", {}) == current.get("arguments", {})
    )

def estimate_tokens(text):
    """Rough token count used for cost limits:
    number of characters / 4, rounded UP. Empty text is 0."""
    return len(text) // 4


def redact_phone(text):
    """Hide 10-digit Indian mobile numbers (first digit 6-9) except the
    last 4 digits: 9876543210 -> XXXXXX3210."""
    return re.sub(r"\b[6-9]\d{9}\b", lambda m: "XXXXXX" + m.group(0)[-4:], text)


