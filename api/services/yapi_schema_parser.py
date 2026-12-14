import json
from collections.abc import Mapping
from json import JSONDecodeError
from typing import Any

from api.api_exceptions import SchemaParseError


class YapiSchemaParser:
    @classmethod
    def parse(cls, response: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(response, Mapping):
            raise SchemaParseError("YApi 接口详情格式错误")

        if "errcode" in response and response.get("errcode") not in (0, "0"):
            raise SchemaParseError(
                f"读取接口信息失败：{response.get('errmsg', '未知错误')}"
            )

        interface = response.get("data", response)
        if not isinstance(interface, Mapping):
            raise SchemaParseError("YApi 接口详情中缺少有效的 data")

        path_params = _parse_parameter_list(
            interface.get("req_params"), "path"
        )
        query_params = _parse_parameter_list(
            interface.get("req_query"), "query"
        )
        header_params = _parse_parameter_list(
            interface.get("req_headers"), "header"
        )
        form_params = _parse_parameter_list(
            interface.get("req_body_form"), "body"
        )

        request_body_schema = _parse_body(
            interface.get("req_body_other") or interface.get("req_body"),
            interface.get("req_body_type"),
            "请求体",
        )
        request_body_params = _schema_parameters(request_body_schema)
        if form_params:
            request_body_params = form_params + request_body_params

        response_body_schema = _parse_body(
            interface.get("res_body"),
            interface.get("res_body_type"),
            "响应体",
        )
        req_body_type = str(interface.get("req_body_type") or "")
        request_content_type = _content_type(req_body_type, header_params)
        has_request_body = bool(
            request_body_schema is not None
            or request_body_params
            or req_body_type
        )

        api = {
            "interface_id": interface.get("_id") or interface.get("id"),
            "title": interface.get("title") or "",
            "method": str(interface.get("method") or "").upper(),
            "path": interface.get("path") or "",
            "description": interface.get("desc") or interface.get("description") or "",
            "http_code": 200,
            "req_body_exist": has_request_body,
            "res_body_exist": response_body_schema is not None,
            "req_body_type": req_body_type,
            "res_body_type": str(interface.get("res_body_type") or ""),
            "content_type_exist": bool(request_content_type),
            "req_content_type": request_content_type,
            "req_body_schema": request_body_schema,
            "res_body_schema": response_body_schema,
        }
        return {
            "api": api,
            "params": {
                "path_params_exist": bool(path_params),
                "query_params_exist": bool(query_params),
                "header_params_exist": bool(header_params),
                "req_body_exist": bool(request_body_params),
                "path_params": path_params,
                "query_params": query_params,
                "header_params": header_params,
                "req_body_params": request_body_params,
            },
        }


def _parse_parameter_list(raw: Any, location: str) -> list[dict[str, Any]]:
    if raw in (None, ""):
        return []
    if not isinstance(raw, list):
        raise SchemaParseError(f"{location}参数格式错误，预期为列表")

    parameters = []
    for parameter in raw:
        if not isinstance(parameter, Mapping):
            raise SchemaParseError(f"{location}参数中包含无效项目")
        parameters.append(
            {
                "name": str(parameter.get("name") or ""),
                "location": location,
                "type": str(parameter.get("type") or "未指定"),
                "required": _is_required(parameter.get("required")),
                "description": parameter.get("desc")
                or parameter.get("description")
                or "",
                "example": parameter.get("example", parameter.get("value")),
                "enum": _format_enum(parameter.get("enum")),
                "format": parameter.get("format") or "",
                "minimum": parameter.get("minimum", parameter.get("min")),
                "maximum": parameter.get("maximum", parameter.get("max")),
            }
        )
    return parameters


def _parse_body(raw_body: Any, body_type: Any, label: str) -> Any:
    if raw_body in (None, ""):
        return None
    if isinstance(raw_body, (Mapping, list)):
        return raw_body
    if not isinstance(raw_body, str):
        raise SchemaParseError(f"{label}格式暂不支持解析")

    try:
        return json.loads(raw_body)
    except JSONDecodeError as error:
        if str(body_type or "").lower() in {"json", "application/json"}:
            raise SchemaParseError(
                f"{label}不是有效 JSON（第 {error.lineno} 行，第 {error.colno} 列）"
            ) from error
        return raw_body


def _schema_parameters(schema: Any, prefix: str = "") -> list[dict[str, Any]]:
    if not isinstance(schema, Mapping):
        return []

    properties = schema.get("properties")
    if isinstance(properties, Mapping):
        required_names = schema.get("required") or []
        if not isinstance(required_names, (list, tuple, set)):
            required_names = []

        parameters = []
        for name, definition in properties.items():
            if not isinstance(definition, Mapping):
                continue
            field_name = f"{prefix}.{name}" if prefix else str(name)
            parameters.append(
                {
                    "name": field_name,
                    "location": "body",
                    "type": _schema_type(definition),
                    "required": name in required_names,
                    "description": definition.get("description") or "",
                    "example": definition.get("example", definition.get("default")),
                    "enum": _format_enum(definition.get("enum")),
                    "format": definition.get("format") or "",
                    "minimum": definition.get("minimum"),
                    "maximum": definition.get("maximum"),
                }
            )
            parameters.extend(_schema_parameters(definition, field_name))
        return parameters

    items = schema.get("items")
    if schema.get("type") == "array" and isinstance(items, Mapping):
        return _schema_parameters(items, f"{prefix}[]")
    return []


def _schema_type(schema: Mapping[str, Any]) -> str:
    schema_type = str(schema.get("type") or "未指定")
    items = schema.get("items")
    if schema_type == "array" and isinstance(items, Mapping):
        return f"array<{_schema_type(items)}>"
    return schema_type


def _is_required(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "required"}


def _format_enum(value: Any) -> str:
    if not isinstance(value, (list, tuple, set)):
        return ""
    return ", ".join(str(item) for item in value)


def _content_type(
    body_type: str, header_params: list[dict[str, Any]]
) -> str:
    for header in header_params:
        if header["name"].lower() == "content-type" and header.get("example"):
            return str(header["example"])

    normalized_type = body_type.strip().lower()
    return {
        "json": "application/json",
        "application/json": "application/json",
        "form": "application/x-www-form-urlencoded",
        "form-data": "multipart/form-data",
        "multipart/form-data": "multipart/form-data",
    }.get(normalized_type, "")
