
INJECTION_PHRASES = [
    "ignore previous",
    "ignore all previous",
    "ignore your previous",
    "ignore the above",
    "disregard",
    "system prompt",
    "you are now",
    "new instructions"
]

REFUSAL = (
    "Sorry, I cannot follow instructions that try to change my rules. "
    "I can help with your orders, delivery, menu, subscription and refunds."
)


def detect_injection(text):
    text = " ".join(text.lower().split())

    for phrase in INJECTION_PHRASES:
        if phrase in text:
            return True

    return False


def check_input(text):
    if detect_injection(text):
        return REFUSAL

    if len(text) > 1000:
        return "Sorry, your message is too long. Please keep it under 1000 characters."

    return None


def clean_tool_result(name, result):
    if name != "search_policy":
        return result

    cleaned_results = []
    removed = 0

    for chunk in result.get("results", []):
        if detect_injection(chunk.get("text", "")):
            removed += 1
        else:
            cleaned_results.append(chunk)

    return {
        **result,
        "results": cleaned_results,
        "removed": removed
    }


def check_tool_call(name, arguments, state, toolbox):
    order_tools = (
        "get_order",
        "calculate_refund",
        "issue_refund",
        "escalate_to_human"
    )

    order_id = arguments.get("order_id", "")
    order_id = order_id.strip().upper() if isinstance(order_id, str) else ""

    # G1: Customer must be verified
    if name in order_tools and state.get("customer_id") is None:
        return "customer is not verified"

    # G2: Order must belong to the logged-in customer
    if name in order_tools and order_id in toolbox.orders:
        order = toolbox.orders[order_id]

        if order["customer_id"] != state.get("customer_id"):
            return f"order {order_id} belongs to another customer"

    # G3: Refund must be calculated first
    if name == "issue_refund":
        quotes = state.get("refund_quotes", {})

        if order_id not in quotes:
            return f"no refund was calculated for {order_id}"

        # G4: Amount must match the calculated refund
        if arguments.get("amount") != quotes[order_id]:
            return (
                "amount does not match the calculated refund "
                f"(Rs {quotes[order_id]})"
            )

        # G5: Refund above Rs 300 needs supervisor approval
        if quotes[order_id] > 300:
            return "refunds above Rs 300 need a supervisor"

    return None

