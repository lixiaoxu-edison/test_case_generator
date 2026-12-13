# YApi 接口解析改动说明

本文说明当前分支相对 `main` 的接口解析相关改动，涵盖解析器、后端解析接口、接口列表页、配置弹窗和测试。当前功能负责解析并展示 YApi 接口定义；配置保存、测试用例生成和导出不在本次实现范围内。

## 数据流

```text
接口列表页
  ├─ GET 接口详情
  ├─ POST 接口详情到解析接口
  └─ 在配置 iframe 中接收并展示解析结果
         ↑
后端 parseSchema
  └─ YapiSchemaParser.parse
       ├─ 规范化接口与参数
       └─ 解析请求体、响应体 Schema
```

成功时解析接口返回如下结构：

```json
{
  "code": 0,
  "message": {
    "api": {},
    "params": {}
  }
}
```

`api` 保存接口元信息、请求/响应体 Schema 和 Content-Type 等接口级信息；`params` 按路径、查询、请求头和请求体分类保存参数。

## 文件改动

### `api/services/yapi_schema_parser.py`

将原先只有基本骨架的 `YapiSchemaParser.parse` 补全为 YApi 接口定义到内部统一结构的转换入口。

- `YapiSchemaParser.parse(response)`：检查输入及 YApi `errcode`，读取响应中的 `data`，组织接口元信息和参数分类；调用下列辅助函数完成细节解析。返回 `api` 与 `params` 两部分，供视图/API 消费。
- `_parse_parameter_list(raw, location)`：解析 YApi 的路径参数、查询参数、请求头和表单字段列表，统一输出名称、位置、类型、必填、说明、示例、枚举、格式及数值范围。
- `_parse_body(raw_body, body_type, label)`：将对象形式或 JSON 字符串形式的请求体/响应体转换为 Python 结构。非 JSON 类型的原始文本保留；声明为 JSON 但内容无效时，抛出带行列位置的 `SchemaParseError`，避免把损坏的 JSON 当成有效 Schema。
- `_schema_parameters(schema, prefix)`：递归读取 JSON Schema 的 `properties` 和数组 `items`，展开嵌套对象字段，并用点号/`[]` 表示字段路径。
- `_schema_type(schema)`：统一返回字段类型，并为数组附上元素类型，例如 `array<string>`。
- `_is_required(value)`：兼容 YApi 常见的布尔值及 `"1"`、`"true"` 等必填标识格式。
- `_format_enum(value)`：将枚举列表格式化为适合页面展示的字符串。
- `_content_type(body_type, header_params)`：优先使用请求头中明确提供的 Content-Type；没有时根据请求体类型推导 JSON、表单或 multipart 类型。

同时增加请求体/响应体是否存在、请求 Content-Type、接口 ID、方法、路径和描述等字段，便于配置页后续直接使用，而不必重复理解 YApi 原始格式。

### `api/views.py`

- `parseSchema(request, interface_id)` 是解析 API 入口：只接受 POST，读取 JSON 请求体并调用 `YapiSchemaParser.parse`。空数据和非法 JSON 返回 400，解析失败返回 422，成功返回 200 和统一解析结果。
- 相较原实现，将解析错误从 401 改为 422。401 表示认证未通过，不适合描述格式/Schema 无法解析；422 更准确地表示请求可读取但语义内容无法处理。
- 将成功状态从 201 改为 200。该接口只计算并返回解析结果，没有创建资源，因此不应使用表示资源已创建的 201。

接口详情读取、YApi 登录和项目会话流程没有因本次解析功能而改变。

### `api/urls.py`

- 清理未使用的 `admin`、`path`、`include` 导入，并将视图导入和路由定义整理为多行格式。
- 保留并明确列出接口列表、接口详情、`interface_parser` 解析 API 和 `interface_config` 配置页路由。路由行为不变，整理后的结构便于确认前端请求与后端视图的对应关系。

### `templates/api/interface_list.html`

接口列表仍负责选择并查看接口，但配置按钮现在会按完整的“详情 → 解析 → 配置页”流程工作。

- 接口按钮通过 `data-api-url`、`data-parser-url`、`data-config-url` 保存由 Django URL 反向解析得到的地址，避免在 JavaScript 中自行拼接接口 ID 和 URL。
- `fetchJson(url, options)` 统一发送 fetch 请求、解析 JSON 响应，并在 HTTP 错误时抛出服务端错误信息，供页面显示。
- `getCookie(key)` 改为先将 cookie 拆分为列表并逐项检查，匹配时立即返回解码后的值；找不到时返回 `null`。此前它通过临时变量保存结果并在循环结束后返回。修改后逻辑更直接，并通过 `startsWith(key + '=')` 避免错误匹配名称相似的 cookie。解析 API 使用它读取 `csrftoken`，并放入 `X-CSRFToken` 请求头，满足 Django 对 POST 请求的 CSRF 校验。
- 接口列表点击处理器会禁用配置按钮，获取并展示详情；成功后保存当前接口数据并启用按钮，失败时显示错误且清除当前选择，防止把上一个接口的内容误传给解析器。
- 配置按钮处理器将当前接口详情以 JSON POST 到解析 API；成功后打开 SweetAlert2 iframe，并在 iframe 加载后通过 `postMessage` 将解析结果传给配置页。目标来源使用当前站点 origin，而不是通配符。
- 增加隐藏的 CSRF 表单，使 Django 能为页面设置 CSRF cookie；页面的解析请求据此携带 token。
- 将接口详情展示改为 `textContent`，并对解析错误统一弹出错误提示。

### `templates/testcase_config/testcase_config.html`

把原先只接收消息并弹出 JSON 的占位页面改为解析结果展示页面。

- `addTextCell(row, value)` 创建表格单元格并通过 `textContent` 写入值，缺失值显示为 `-`。
- `renderParameterGroup(container, title, parameters)` 按参数类型创建表格，展示参数名、类型、必填、说明、示例和范围/枚举；没有参数时显示空状态。
- `message` 事件处理器只接受来自同源父窗口的 `PARSER_RESULT` 消息，并验证解析响应结构。成功时展示接口元信息、请求/响应 Schema 及路径、查询、请求头、请求体参数；失败时展示错误信息。
- 使用 DOM API 和 `textContent` 而非将接口定义拼入 HTML 字符串，避免接口描述或参数内容被浏览器当作 HTML 执行。
- 保留接口级配置表单外观，并预填解析结果中的默认 HTTP 状态码。当前“保存”按钮尚未接入后端持久化逻辑，参数级规则也尚未实现。

### `api/tests.py`

将 Django 默认的空测试文件替换为 `YapiSchemaParserTests`，覆盖：

- 接口元信息、路径/查询/请求头参数、嵌套 JSON 请求体字段及必填标记解析。
- 请求 Content-Type 推导、请求体/响应体存在状态。
- 非 JSON 原始请求体内容保留。
- YApi 错误响应和无效 JSON Schema 转换为 `SchemaParseError`。

这些测试聚焦解析器行为，不依赖数据库或实际 YApi 服务。

## 当前范围与后续工作

本次完成的是接口定义的解析和配置页展示。它为后续配置与用例生成提供统一输入，但尚未实现：

- 保存接口级或参数级测试配置。
- 根据参数规则生成正常/异常测试用例。
- 导出 Excel、Postman Collection 等格式。
