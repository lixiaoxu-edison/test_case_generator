import json
from json import JSONDecodeError

from api.api_exceptions import SchemaParseError


class YapiSchemaParser():
    def __init__(self):
        pass

    @classmethod
    def parse(cls, data: dict):
        if data.get('errorcode') != 0 and data.get('errmsg') != '成功！':
            raise SchemaParseError('读取到的接口信息异常，请尝试重新登录')
        try:
            parse_result = {'api': {
                'http_code': 200,
                'req_body_exist': False,
                'res_body_exist': False,
                'req_body_type': '',
                'res_body_type': '',
                'content_type_exist': False,
                "req_content_type": ''
            }, 'params': {
                "path_params_exist": False,
                "query_params_exist": False,
                'req_body_exist': False,
                'path_params': [],
                'query_params': [],
                'req_body_params': {}
            }}
            schema = data.get('data')
            method = schema.get("method") or ''
            path_params: list = schema.get('req_params')
            query_params: list = schema.get('req_query')
            req_body_params = schema.get('req_body')
            try:
                req_body_params: dict = json.loads(req_body_params)
            except JSONDecodeError:
                raise
            if method == "GET":
                pass
                # if
                # schema.get('query_path', {}).get
            elif method == "POST":
                pass
            elif method == "PUT":
                pass
            elif method == "DELETE":
                pass
            interface_id = schema.get('_id')

        except Exception:
            raise
        return parse_result