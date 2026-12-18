
import csv
import json
from pathlib import Path
from datetime import datetime

from rag import PolicySearch


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": "Get the details and delivery status of a customer order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The customer order ID."
                    }
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_pincode",
            "description": "Check whether a pincode is serviceable.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pincode": {
                        "type": "string",
                        "description": "The six-digit delivery pincode."
                    }
                },
                "required": ["pincode"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_policy",
            "description": "Search the KTS business policies.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The policy question to search for."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_refund",
            "description": "Calculate the refund amount for a delivered order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The customer order ID."
                    },
                    "reason": {
                        "type": "string",
                        "description": "The reason for the refund.",
                        "enum": ["late", "quality", "wrong_item"]
                    }
                },
                "required": ["order_id", "reason"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "issue_refund",
            "description": "Issue an approved refund for an order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The customer order ID."
                    },
                    "amount": {
                        "type": "integer",
                        "description": "The refund amount in rupees."
                    }
                },
                "required": ["order_id", "amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Escalate a customer issue to a human supervisor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The customer order ID."
                    },
                    "summary": {
                        "type": "string",
                        "description": "A short summary of the issue."
                    }
                },
                "required": ["order_id", "summary"]
            }
        }
    }
]


class Toolbox:

    def __init__(self, data_dir="data", docs_dir="docs"):
        data_path = Path(data_dir)

        with open(data_path / "orders.csv", newline="", encoding="utf-8") as file:
            rows = csv.DictReader(file)
            self.orders = {
                row["order_id"]: row for row in rows
            }

        with open(data_path / "zones.csv", newline="", encoding="utf-8") as file:
            rows = csv.DictReader(file)
            self.zones = {
                row["pincode"]: row for row in rows
            }

        self.search = PolicySearch(docs_dir)
        self.refunds = []
        self.escalations = []

    def get_order(self, order_id):
        order_id = order_id.strip().upper()
        order = self.orders.get(order_id)

        if order is None:
            return {"error": f"order {order_id} not found"}

        delivered_time = order["delivered_time"].strip()
        promised_time = order["promised_time"].strip()

        late_minutes = None

        if delivered_time:
            delivered = datetime.strptime(delivered_time, "%H:%M")
            promised = datetime.strptime(promised_time, "%H:%M")
            late_minutes = int((delivered - promised).total_seconds() / 60)

        return {
            "order_id": order["order_id"],
            "customer_id": order["customer_id"],
            "items": order["items"],
            "payment": order["payment"],
            "status": order["status"],
            "promised_time": promised_time,
            "amount": int(order["amount"]),
            "delivered_time": delivered_time if delivered_time else None,
            "late_minutes": late_minutes
        }

    def check_pincode(self, pincode):
        pincode = pincode.strip()

        if len(pincode) != 6 or not pincode.isdigit():
            return {"error": "pincode must have 6 digits"}

        zone = self.zones.get(pincode)

        if zone is None:
            return {
                "pincode": pincode,
                "area": None,
                "serviceable": False,
                "delivery_fee": None
            }

        serviceable = zone["serviceable"].strip().lower() in (
            "yes", "true", "1"
        )

        return {
            "pincode": pincode,
            "area": zone["area"],
            "serviceable": serviceable,
            "delivery_fee": int(zone["delivery_fee"]) if serviceable else None
        }

    def search_policy(self, query):
        return {
            "query": query,
            "results": self.search.search(query, k=3)
        }

    def calculate_refund(self, order_id, reason):
        order = self.get_order(order_id)

        if "error" in order:
            return order

        if order["status"] != "Delivered":
            return {
                "error": (
                    f'order {order["order_id"]} is {order["status"]}; '
                    "only delivered orders can be refunded"
                )
            }

        if reason == "late":
            minutes = order["late_minutes"]

            if minutes >= 60:
                percent = 50
            elif minutes >= 30:
                percent = 25
            else:
                percent = 0

        elif reason == "quality":
            percent = 50

        elif reason == "wrong_item":
            percent = 100

        else:
            return {"error": "invalid refund reason"}

        refund = (order["amount"] * percent + 50) // 100

        return {
            "order_id": order["order_id"],
            "reason": reason,
            "percent": percent,
            "refund": refund,
            "needs_approval": refund > 300
        }

    def issue_refund(self, order_id, amount):
        order_id = order_id.strip().upper()

        if order_id not in self.orders:
            return {"error": f"order {order_id} not found"}

        if any(item["order_id"] == order_id for item in self.refunds):
            return {"error": f"order {order_id} already refunded"}

        refund = {
            "order_id": order_id,
            "amount": amount,
            "refund_id": "RF-" + order_id
        }

        self.refunds.append(refund)
        return refund.copy()

    def escalate_to_human(self, order_id, summary):
        ticket_number = len(self.escalations) + 1

        escalation = {
            "ticket": f"ESC-{ticket_number:03d}",
            "order_id": order_id,
            "summary": summary,
            "message": "A supervisor will call you within 2 hours."
        }

        self.escalations.append(escalation)

        return {
            "ticket": escalation["ticket"],
            "message": escalation["message"]
        }

    def call(self, name, arguments):
        functions = {
            "get_order": self.get_order,
            "check_pincode": self.check_pincode,
            "search_policy": self.search_policy,
            "calculate_refund": self.calculate_refund,
            "issue_refund": self.issue_refund,
            "escalate_to_human": self.escalate_to_human
        }

        if name not in functions:
            return {"error": f"unknown tool: {name}"}

        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except (json.JSONDecodeError, TypeError):
                return {"error": "arguments are not valid JSON"}

        if not isinstance(arguments, dict):
            return {"error": "arguments are not valid JSON"}

        schema = next(
            item["function"]
            for item in TOOLS
            if item["function"]["name"] == name
        )

        properties = schema["parameters"]["properties"]
        required = schema["parameters"]["required"]

        for argument in required:
            if argument not in arguments:
                return {"error": f"missing argument: {argument}"}

        for argument, value in arguments.items():
            if argument not in properties:
                return {"error": f"unexpected argument: {argument}"}

            expected_type = properties[argument]["type"]

            if expected_type == "string" and not isinstance(value, str):
                return {"error": f"argument {argument} must be string"}

            if expected_type == "integer" and type(value) is not int:
                return {"error": f"argument {argument} must be integer"}

            allowed_values = properties[argument].get("enum")

            if allowed_values is not None and value not in allowed_values:
                choices = ", ".join(allowed_values)
                return {
                    "error": f"{argument} must be one of: {choices}"
                }

        try:
            return functions[name](**arguments)
        except Exception as error:
            return {"error": f"tool failed: {type(error).__name__}"}
