
# KTS Customer Support AI Agent

## 1. What the agent does

The Kurinji Tiffin Service (KTS) AI Agent is a Python-based customer support assistant. It helps customers check order status, find delivery areas, understand business policies and request refunds. It uses order information from CSV files and retrieves answers from policy documents. The agent uses a tool-calling loop to perform customer support tasks.

## 2. Tools and permissions

The agent provides six tools:

- get_order: Retrieves order details and delivery status.
- check_pincode: Checks delivery availability and fees.
- search_policy: Searches business policy documents.
- calculate_refund: Calculates eligible refund amounts.
- issue_refund: Issues a refund after the required checks.
- escalate_to_human: Sends an issue to a human supervisor.

Order-related tools require customer verification. The agent must not invent order or policy information.

## 3. Guardrails

The agent uses input validation to detect known prompt-injection phrases and reject messages that attempt to change its rules. It also blocks messages longer than 1000 characters.

Retrieved policy content is checked for malicious instructions before being passed to the model. Tool-level guardrails verify customer identity, order ownership, refund calculation, refund amount and supervisor approval for refunds above Rs 300.

A phrase list is easy to get around, so these guardrails cannot guarantee protection against every possible attack.

## 4. Evaluation results

The official evaluation with guardrails passed 10 out of 12 cases (83.3%). Without guardrails, it passed 7 out of 12 cases (58.3%). This comparison demonstrates the importance of input, document and tool-call protection.

The custom evaluation passed 2 out of 3 cases (66.7%). MY03 exposed a weakness in the current RuleLLM: it did not call the get_order tool for a question about missing delivery-time information.

## 5. Limitations and safe use

The agent uses a local RuleLLM for predictable testing and does not connect to a real payment system. Its responses depend on the supplied order data and policy documents. Prompt-injection detection uses a limited phrase list and may miss unfamiliar attacks. Refunds above Rs 300 require human supervisor approval. Human review is recommended for uncertain, sensitive or exceptional customer requests.
