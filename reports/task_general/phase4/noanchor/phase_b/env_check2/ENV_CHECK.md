# Phase B CPU environment check: 124 / 125 bug-fix tasks ready (**FAIL**)

| Repository | Tasks | Ready | Set-up failed | Expected tests failing at the start | Expected tests absent at the start (dropped) | Set-up s (median / max) | venv MB (median / max) |
|---|---|---|---|---|---|---|---|
| aiohttp | 12 | 12 | 0 | 0 | 0 | 15.6 / 22.4 | 346.0 / 355.0 |
| arrow | 2 | 2 | 0 | 0 | 1 | 6.3 / 6.3 | 97.0 / 97.0 |
| cattrs | 11 | 11 | 0 | 0 | 0 | 1.7 / 5.9 | 134.0 / 134.0 |
| fastmcp | 12 | 12 | 0 | 0 | 5 | 4.7 / 6.3 | 315.0 / 315.0 |
| instructor | 13 | 13 | 0 | 0 | 0 | 2.0 / 7.3 | 874.0 / 956.0 |
| litestar | 11 | 10 | 0 | 1 | 0 | 1.7 / 6.3 | 519.0 / 530.0 |
| marshmallow | 11 | 11 | 0 | 0 | 0 | 2.4 / 2.8 | 86.0 / 209.0 |
| packaging | 13 | 13 | 0 | 0 | 3 | 3.5 / 3.9 | 36.0 / 37.0 |
| pendulum | 11 | 11 | 0 | 0 | 1 | 36.6 / 50.8 | 65.0 / 69.0 |
| pydantic | 2 | 2 | 0 | 0 | 0 | 58.4 / 58.4 | 413.0 / 413.0 |
| pydantic-ai | 4 | 4 | 0 | 0 | 0 | 10.4 / 53.1 | 6142.0 / 6142.0 |
| rich | 3 | 3 | 0 | 0 | 0 | 10.2 / 30.4 | 59.0 / 109.0 |
| scrapy | 5 | 5 | 0 | 0 | 3 | 4.4 / 6.6 | 207.0 / 208.0 |
| sqlglot | 14 | 14 | 0 | 0 | 2 | 8.6 / 11.0 | 289.0 / 289.0 |
| werkzeug | 1 | 1 | 0 | 0 | 0 | 11.6 / 11.6 | 121.0 / 121.0 |

```
{
 "rechecked": 15,
 "exceptions": [
  "bf-litestar-90f5e710"
 ],
 "code": "ce9aa33f559172d1600c1d0e76456c90cf3e4940",
 "rust": {
  "toolchain": "1.97.0",
  "rustc": "rustc 1.97.0 (2d8144b78 2026-07-07)",
  "cargo": "cargo 1.97.0 (c980f4866 2026-06-30)",
  "install_seconds": 12.0,
  "disk_mb": 614
 },
 "python_311": "3.11.18"
}
```

## Failures

- `bf-litestar-90f5e710`: {"present_failing": [{"file": "tests/unit/test_testing/test_test_client.py", "id": "tests.unit.test_testing.test_test_client::test_client_warns_not_initialized_async", "status": "failed"}], "unparsed": []}

## Expected tests dropped by the v2 filter (absent at the start, or failing here)

- `bf-arrow-403c29fd` missing: `tests/test_arrow.py::tests.test_arrow.TestArrowShift::test_shift_with_imaginary_check`
- `bf-fastmcp-00fd0af9` missing: `tests/tools/tool/test_output_schema.py::tests.tools.tool.test_output_schema.TestToolFromFunctionOutputSchema::test_simple_return_annotation[annotation5]`
- `bf-fastmcp-00fd0af9` missing: `tests/tools/tool_transform/test_schemas.py::tests.tools.tool_transform.test_schemas.TestTransformToolOutputSchema::test_none_transform_explicit_schema_takes_precedence[do_nothing_async]`
- `bf-fastmcp-00fd0af9` missing: `tests/tools/tool_transform/test_schemas.py::tests.tools.tool_transform.test_schemas.TestTransformToolOutputSchema::test_none_transform_explicit_schema_takes_precedence[do_nothing_guarded_async]`
- `bf-fastmcp-00fd0af9` missing: `tests/tools/tool_transform/test_schemas.py::tests.tools.tool_transform.test_schemas.TestTransformToolOutputSchema::test_unspecified_transform_retains_parent_schema[False]`
- `bf-fastmcp-00fd0af9` missing: `tests/tools/tool_transform/test_schemas.py::tests.tools.tool_transform.test_schemas.TestTransformToolOutputSchema::test_unspecified_transform_retains_parent_schema[True]`
- `bf-litestar-90f5e710` failed: `tests/unit/test_testing/test_test_client.py::tests.unit.test_testing.test_test_client::test_client_warns_not_initialized_async`
- `bf-packaging-5a7d3386` missing: `tests/test_requirements.py::tests.test_requirements.TestRequirementParsing::test_nonempty_arbitrary_version[===arbitrarystring , != 1.0]`
- `bf-packaging-8c37b047` missing: `tests/test_licenses.py::tests.test_licenses::test_ascii_licenseref_preserves_spelling[licenseref-Kustom OR LICENSEREF-kUSTOM-LicenseRef-Kustom OR LicenseRef-Kustom]`
- `bf-packaging-cf2cdf09` missing: `tests/test_tags.py::tests.test_tags.TestCPythonTags::test_no_abi3_in_threaded_interpreter[abis0]`
- `bf-pendulum-754ed58a` missing: `tests/duration/test_behavior.py::tests.duration.test_behavior::test_deepcopy[duration0-expected0]`
- `bf-scrapy-0778a741` missing: `tests/test_downloadermiddleware_redirect.py::tests.test_downloadermiddleware_redirect.TestRedirectMiddleware::test_redirect_target_has_percent_encoded_number_sign`
- `bf-scrapy-23abf7e1` missing: `tests/test_utils_response.py::tests.test_utils_response::test_inject_base_url[Doctype]`
- `bf-scrapy-54da6c88` missing: `tests/test_extension_throttle.py::tests.test_extension_throttle::test_mindelay_definition[setting0-0]`
- `bf-sqlglot-0c79658d` missing: `tests/dialects/test_postgres.py::tests.dialects.test_postgres.TestPostgres::test_array_query_constructor`
- `bf-sqlglot-c891883e` missing: `tests/dialects/test_risingwave.py::tests.dialects.test_risingwave.TestRisingWave::test_heredoc`
