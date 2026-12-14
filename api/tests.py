import unittest

from api.api_exceptions import SchemaParseError
from api.services.yapi_schema_parser import YapiSchemaParser


class YapiSchemaParserTests(unittest.TestCase):
    def test_parses_interface_parameters_and_nested_request_schema(self):
        result = YapiSchemaParser.parse({
            "errcode": 0,
            "data": {
                "_id": 13,
                "title": "Create book",
                "method": "POST",
                "path": "/api/books",
                "desc": "Create a book",
                "req_params": [{"name": "book_id", "required": "1"}],
                "req_query": [{"name": "verbose", "type": "boolean"}],
                "req_headers": [
                    {"name": "Content-Type", "value": "application/json"}
                ],
                "req_body_type": "json",
                "req_body_other": (
                    '{"type":"object","required":["title"],"properties":{'
                    '"title":{"type":"string"},'
                    '"author":{"type":"object","properties":{'
                    '"name":{"type":"string"}}}}}'
                ),
                "res_body_type": "json",
                "res_body": '{"ok":true}',
            },
        })

        self.assertEqual(result["api"]["method"], "POST")
        self.assertEqual(result["api"]["interface_id"], 13)
        self.assertEqual(result["api"]["path"], "/api/books")
        self.assertEqual(result["api"]["req_content_type"], "application/json")
        self.assertTrue(result["api"]["req_body_exist"])
        self.assertTrue(result["api"]["res_body_exist"])
        self.assertEqual(
            [(item["name"], item["required"])
             for item in result["params"]["req_body_params"]],
            [
                ("title", True),
                ("author", False),
                ("author.name", False),
            ],
        )
        self.assertEqual(result["params"]["path_params"][0]["name"], "book_id")
        self.assertEqual(result["params"]["query_params"][0]["name"], "verbose")

    def test_preserves_non_json_body_text(self):
        result = YapiSchemaParser.parse({
            "data": {
                "req_body_type": "raw",
                "req_body_other": "plain text body",
            },
        })

        self.assertEqual(result["api"]["req_body_schema"], "plain text body")

    def test_rejects_yapi_error_response(self):
        with self.assertRaises(SchemaParseError):
            YapiSchemaParser.parse({"errcode": 400, "errmsg": "invalid token"})

    def test_rejects_invalid_json_request_schema(self):
        with self.assertRaises(SchemaParseError):
            YapiSchemaParser.parse({
                "errcode": 0,
                "data": {
                    "req_body_type": "json",
                    "req_body_other": "{not-json",
                },
            })
