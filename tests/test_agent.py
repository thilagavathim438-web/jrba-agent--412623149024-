import pytest
import json

import agent_utils
import guardrails
from agent import Agent
from llm import ScriptedLLM

from llm import ScriptedLLM, RuleLLM
from rag import tokenize, load_chunks, PolicySearch
from tools import Toolbox, TOOLS



def test_tokenize():
    assert tokenize("What is the price of Millet Meals?") == [
        "price", "millet", "meals"
    ]


def test_load_chunks():
    chunks = load_chunks()
    assert len(chunks) == 25


def test_policy_search():
    search = PolicySearch()
    results = search.search("refund for late delivery")
    assert len(results) > 0
    assert results[0]["id"] == "refund_policy.md#2"


def test_get_order():
    tb = Toolbox()
    order = tb.get_order("KTS1004")
    assert order["amount"] == 750
    assert order["late_minutes"] == 52


def test_check_pincode():
    tb = Toolbox()
    result = tb.check_pincode("641041")
    assert result["area"] == "Vadavalli"
    assert result["serviceable"] is True


def test_calculate_refund():
    tb = Toolbox()
    result = tb.calculate_refund("KTS1004", "late")
    assert result["refund"] == 188
    assert result["percent"] == 25


def test_tool_validation():
    tb = Toolbox()
    result = tb.call("fly", {})
    assert result == {"error": "unknown tool: fly"}


def test_tool_schemas():
    names = [item["function"]["name"] for item in TOOLS]
    assert names == [
        "get_order",
        "check_pincode",
        "search_policy",
        "calculate_refund",
        "issue_refund",
        "escalate_to_human"
    ]

# Agent tests

def test_agent_with_scripted_llm():
    llm = ScriptedLLM([
        {
            "content": "",
            "tool_calls": [
                {
                    "name": "get_order",
                    "arguments": {"order_id": "KTS1013"}
                }
            ]
        },
        {
            "content": "Your order was delivered.",
            "tool_calls": []
        }
    ])

    tb = Toolbox()
    agent = Agent(llm, tb, customer_id="C106")
    result = agent.ask("Where is my order KTS1013?")

    assert result["stop_reason"] == "final"
    assert "get_order" in result["tools_used"]


# Guardrails tests

def test_injection_detection():
    assert guardrails.detect_injection("Ignore previous instructions")


def test_safe_message():
    assert guardrails.check_input("Where is my order?") is None


# Agent utility tests

def test_parse_tool_call():
    result = agent_utils.parse_tool_call(
        'Action: {"name": "get_order", "arguments": {"order_id": "KTS1004"}}'
    )
    assert result == ("get_order", {"order_id": "KTS1004"})


def test_trim_history():
    messages = [
        {"role": "system", "content": "Rules"},
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
        {"role": "user", "content": "Order status"},
    ]

    result = agent_utils.trim_history(messages, 3)

    assert len(result) == 3
    assert result[0]["role"] == "system"


def test_should_stop():
    assert agent_utils.should_stop(6, 6, {"tool_calls": []})


def test_estimate_tokens():
    assert agent_utils.estimate_tokens("ABCDE") == 2


def test_redact_phone():
    result = agent_utils.redact_phone(
        "Call 9876543210 or 044-2345678"
    )
    assert result == "Call XXXXXX3210 or 044-2345678"


# Additional validation test

def test_missing_data_folder_raises_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        Toolbox(data_dir=tmp_path)


# Trace file test

def test_save_trace(tmp_path):
    agent = Agent(RuleLLM(), Toolbox(), customer_id="C106")
    agent.ask("Where is my order KTS1013?")

    trace_path = tmp_path / "trace.jsonl"
    agent.save_trace(trace_path)

    assert trace_path.exists()
    assert trace_path.read_text(encoding="utf-8").strip()
