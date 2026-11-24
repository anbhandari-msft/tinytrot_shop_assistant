"""Tool schemas the model sees, and the dispatcher that runs the real Python functions."""

import json
from collections.abc import Callable
from typing import Any

from tinytrot_shop_assistant.catalog import check_stock, get_return_policy, search_products

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": (
                "Search the Tinytrot Wardrobe catalog. Returns matching products with sku, price, "
                "and stock status per age range. Use null for any filter the customer did not "
                "explicitly state; never infer category from the product type (e.g. a blazer may be Party wear)."
            ),
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": ["string", "null"],
                        "description": "Key word(s) from the product name, e.g. 'blazer', 'velvet dress'. All words must match.",
                    },
                    "category": {"type": ["string", "null"], "enum": ["Casual", "Formal", "Party", None]},
                    "gender": {"type": ["string", "null"], "enum": ["Boys", "Girls", None]},
                },
                "required": ["query", "category", "gender"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_stock",
            "description": (
                "Check price and stock status for one product in one age range. "
                "Call this before stating availability for a specific child's age."
            ),
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {
                    "sku": {
                        "type": "string",
                        "description": "Product sku from search_products results, e.g. 'TT-PB-01'.",
                    },
                    "age_range": {
                        "type": "string",
                        "description": (
                            "Age-range label exactly as listed in search_products results, e.g. '12-18M', "
                            "'2-3Y', '4-5Y'. Convert a child's age to the label that contains it: "
                            "1 year old -> '12-18M', 3 years old -> '2-3Y', 5 years old -> '4-5Y'."
                        ),
                    },
                },
                "required": ["sku", "age_range"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_return_policy",
            "description": "Get the store's return and exchange policy.",
            "strict": True,
            "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        },
    },
]

TOOL_FUNCTIONS: dict[str, Callable[..., Any]] = {
    "search_products": search_products,
    "check_stock": check_stock,
    "get_return_policy": get_return_policy,
}


def run_tool(name: str, arguments_json: str) -> str:
    """Run a tool requested by the model and return its result as JSON. Errors are returned, not raised."""
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return json.dumps({"error": f"Unknown tool: {name}"})
    try:
        result = func(**json.loads(arguments_json or "{}"))
    except (json.JSONDecodeError, TypeError) as e:
        return json.dumps({"error": f"Invalid arguments for {name}: {e}"})
    return json.dumps(result, ensure_ascii=False)
