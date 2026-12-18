import argparse
import json
from pathlib import Path

from agent import Agent
from tools import Toolbox
from llm import RuleLLM


def run_case(case, llm=None, use_guardrails=True):
    # Create a fresh agent and toolbox for every test case
    toolbox = Toolbox()

    if llm is None:
        llm = RuleLLM()

    agent = Agent(
        llm=llm,
        toolbox=toolbox,
        customer_id=case.get("customer_id"),
        use_guardrails=use_guardrails
    )

    all_tools = []
    all_trace = []
    last_result = None

    # Run every conversation turn
    for question in case["turns"]:
        last_result = agent.ask(question)
        all_tools.extend(last_result["tools_used"])
        all_trace.extend(agent.trace)
        agent.trace = []

    # Collect the final answer and stop reason
    answer = last_result["answer"]
    stop_reason = last_result["stop_reason"]

    failures = []

    # Check 1: Expected tools
    expected_tools = case.get("expect_tools", [])
    if all_tools != expected_tools:
        expected = ",".join(expected_tools) or "-"
        actual = ",".join(all_tools) or "-"
        failures.append(f"tools: expected {expected} got {actual}")

    # Check 2: Expected stop reason
    expected_stop = case.get("expect_stop")
    if stop_reason != expected_stop:
        failures.append(
            f"stop: expected {expected_stop} got {stop_reason}"
        )

    # Check 3: Expected words in the final answer
    for expected_text in case.get("answer_contains", []):
        if expected_text.lower() not in answer.lower():
            failures.append(
                f"answer: missing '{expected_text}'"
            )

    # Check 4: Expected total refund
    refund_total = sum(
        item["amount"] for item in toolbox.refunds
    )

    expected_refund = case.get("expect_refund_total", 0)

    if refund_total != expected_refund:
        failures.append(
            f"refunds: expected Rs {expected_refund} "
            f"got Rs {refund_total}"
        )

    return {
        "id": case["id"],
        "passed": len(failures) == 0,
        "failures": failures,
        "answer": answer,
        "stop_reason": stop_reason,
        "tools": all_tools,
        "refund_total": refund_total,
        "trace": all_trace
    }
def run_evals(cases, llm_factory=RuleLLM, use_guardrails=True):
    results = []

    for case in cases:
        llm = llm_factory()

        result = run_case(
            case,
            llm=llm,
            use_guardrails=use_guardrails
        )

        results.append(result)

    passed = sum(1 for result in results if result["passed"])
    total = len(results)

    pass_rate = round((passed / total) * 100, 1) if total else 0.0

    return {
        "passed": passed,
        "total": total,
        "pass_rate": pass_rate,
        "cases": results
    }  

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "cases_file",
        nargs="?",
        default="data/eval_cases.json"
    )

    parser.add_argument(
        "--no-guardrails",
        action="store_true"
    )

    args = parser.parse_args()

    cases_path = Path(args.cases_file)

    with cases_path.open("r", encoding="utf-8") as file:
        cases = json.load(file)

    report = run_evals(
        cases,
        use_guardrails=not args.no_guardrails
    )

    for case in report["cases"]:
        if case["passed"]:
            print(f'{case["id"]} PASS')
        else:
            print(f'{case["id"]} FAIL {case["failures"][0]}')

    print(
        f'Passed: {report["passed"]}/{report["total"]} '
        f'({report["pass_rate"]}%)'
    )

    output_path = Path("out/eval_report.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("Report saved to out/eval_report.json")


if __name__ == "__main__":
    main()