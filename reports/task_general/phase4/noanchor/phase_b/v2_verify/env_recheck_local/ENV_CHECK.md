# Phase B CPU environment check: 14 / 15 bug-fix tasks ready (**FAIL**)

| Repository | Tasks | Ready | Set-up failed | Expected tests failing at the start | Expected tests absent at the start (dropped) | Set-up s (median / max) | venv MB (median / max) |
|---|---|---|---|---|---|---|---|
| arrow | 1 | 1 | 0 | 0 | 1 | 4.4 / 4.4 | 97.0 / 97.0 |
| fastmcp | 1 | 1 | 0 | 0 | 5 | 3.6 / 3.6 | 315.0 / 315.0 |
| litestar | 1 | 0 | 0 | 1 | 0 | 3.4 / 3.4 | 516.0 / 516.0 |
| packaging | 3 | 3 | 0 | 0 | 3 | 2.4 / 2.7 | 36.0 / 37.0 |
| pendulum | 1 | 1 | 0 | 0 | 1 | 32.5 / 32.5 | 66.0 / 66.0 |
| rich | 2 | 2 | 0 | 0 | 0 | 24.5 / 24.5 | 59.0 / 59.0 |
| scrapy | 3 | 3 | 0 | 0 | 3 | 3.1 / 4.9 | 207.0 / 208.0 |
| sqlglot | 2 | 2 | 0 | 0 | 2 | 7.4 / 7.4 | 289.0 / 289.0 |
| werkzeug | 1 | 1 | 0 | 0 | 0 | 9.4 / 9.4 | 121.0 / 121.0 |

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
