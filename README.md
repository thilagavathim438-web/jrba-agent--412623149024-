
# Kurinji Tiffin Service – AI Customer Support Agent

## Project Overview

This project implements an AI customer support agent for Kurinji Tiffin Service (KTS), a fictional food delivery business in Coimbatore.

The agent helps customers check order status, delivery areas, business policies and refund eligibility. It uses tools and policy documents to provide relevant answers.

## Technologies Used

- Python
- Pytest
- Retrieval-Augmented Generation (RAG)
- JSON and CSV
- Git and GitHub Actions

## Main Features

- Search business policies using BM25 retrieval.
- Retrieve customer order details.
- Check delivery serviceability using pincodes.
- Calculate refund eligibility.
- Issue approved refunds.
- Escalate customer issues to a human supervisor.
- Detect prompt injection and apply safety guardrails.
- Evaluate agent performance using test cases.

## Project Structure

```text
jrba-agent/
├── .github/workflows/tests.yml
├── data/
├── docs/
├── tests/
├── agent.py
├── agent_utils.py
├── rag.py
├── tools.py
├── guardrails.py
├── evals.py
├── llm.py
├── AGENT_CARD.md
├── BUGS.md
├── requirements.txt
└── README.md
```

## Setup Instructions

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the automated tests:

```bash
python -m pytest -v
```

## Run the Agent

```bash
python agent.py --customer C106 "Where is my order KTS1013?"
```

## Run Evaluations

Official evaluation:

```bash
python evals.py
```

Custom evaluation:

```bash
python evals.py data/my_eval_cases.json
```

## Safety

The project includes customer verification, refund approval checks, prompt-injection detection and human escalation.

This is an educational project using sample data. It does not connect to a real payment system.

