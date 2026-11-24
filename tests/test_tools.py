import json

from tinytrot_shop_assistant.tools import TOOLS, TOOL_FUNCTIONS, run_tool


def test_run_tool_returns_result_as_json():
    result = json.loads(run_tool("check_stock", '{"sku": "TT-PD-01", "age_range": "2-3Y"}'))
    assert result["status"] == "in stock"


def test_unknown_tool_returns_error_instead_of_raising():
    assert "error" in json.loads(run_tool("delete_catalog", "{}"))


def test_invalid_json_arguments_return_error():
    assert "error" in json.loads(run_tool("check_stock", "{not json"))


def test_wrong_argument_names_return_error():
    assert "error" in json.loads(run_tool("check_stock", '{"product": "TT-PB-01"}'))


def test_every_schema_has_a_matching_function():
    schema_names = {tool["function"]["name"] for tool in TOOLS}
    assert schema_names == set(TOOL_FUNCTIONS)
