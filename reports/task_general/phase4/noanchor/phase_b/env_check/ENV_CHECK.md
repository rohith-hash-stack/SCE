# Phase B CPU environment check: 110 / 125 bug-fix tasks ready (**FAIL**)

| Repository | Tasks | Ready | Set-up failed | Visible tests failing at the start | Set-up s (median / max) | venv MB (median / max) |
|---|---|---|---|---|---|---|
| aiohttp | 12 | 12 | 0 | 0 | 15.6 / 22.4 | 346.0 / 355.0 |
| arrow | 2 | 1 | 0 | 1 | 6.3 / 6.3 | 97.0 / 97.0 |
| cattrs | 11 | 11 | 0 | 0 | 1.7 / 5.9 | 134.0 / 134.0 |
| fastmcp | 12 | 11 | 0 | 1 | 4.7 / 7.0 | 315.0 / 315.0 |
| instructor | 13 | 13 | 0 | 0 | 2.0 / 7.3 | 874.0 / 956.0 |
| litestar | 11 | 10 | 0 | 1 | 1.7 / 6.1 | 519.0 / 530.0 |
| marshmallow | 11 | 11 | 0 | 0 | 2.4 / 2.8 | 86.0 / 209.0 |
| packaging | 13 | 10 | 0 | 3 | 3.5 / 3.9 | 36.0 / 37.0 |
| pendulum | 11 | 10 | 0 | 1 | 39.0 / 50.8 | 65.0 / 69.0 |
| pydantic | 2 | 2 | 0 | 0 | 58.4 / 58.4 | 413.0 / 413.0 |
| pydantic-ai | 4 | 4 | 0 | 0 | 10.4 / 53.1 | 6142.0 / 6142.0 |
| rich | 3 | 1 | 2 | 0 | 2.0 / 10.2 | 109.0 / 109.0 |
| scrapy | 5 | 2 | 0 | 3 | 4.7 / 7.3 | 207.0 / 208.0 |
| sqlglot | 14 | 12 | 0 | 2 | 8.6 / 11.0 | 289.0 / 289.0 |
| werkzeug | 1 | 0 | 1 | 0 | 4.1 / 4.1 | None / None |

```
{
 "rust": {
  "toolchain": "1.97.0",
  "rustc": "rustc 1.97.0 (2d8144b78 2026-07-07)",
  "cargo": "cargo 1.97.0 (c980f4866 2026-06-30)",
  "install_seconds": 13.1,
  "disk_mb": 614
 },
 "code": "b11d427d62d8af84147594c5e4731ccb584e4f1b",
 "rows": 125,
 "of": 125,
 "cell_seconds": 2447.5
}
```

## Failures

- `bf-arrow-403c29fd`: [{"file": "tests/test_arrow.py", "parsed": true, "passed": 216, "failed": 0, "expected": 217, "expected_passing": 216, "expected_not_passing": ["tests.test_arrow.TestArrowShift::test_shift_with_imaginary_check"], "timeout": null}]
- `bf-fastmcp-00fd0af9`: [{"file": "tests/tools/tool/test_output_schema.py", "parsed": true, "passed": 75, "failed": 0, "expected": 76, "expected_passing": 75, "expected_not_passing": ["tests.tools.tool.test_output_schema.TestToolFromFunctionOutputSchema::test_simple_return_annotation[annotation5]"], "timeout": null}, {"file": "tests/tools/tool_transform/test_schemas.py", "parsed": true, "passed": 24, "failed": 0, "expected": 28, "expected_passing": 24, "expected_not_passing": ["tests.tools.tool_transform.test_schemas.TestTransformToolOutputSchema::test_none_transform_explicit_schema_takes_precedence[do_nothing_async]
- `bf-litestar-90f5e710`: [{"file": "tests/unit/test_testing/test_test_client.py", "parsed": true, "passed": 111, "failed": 17, "expected": 112, "expected_passing": 111, "expected_not_passing": ["tests.unit.test_testing.test_test_client::test_client_warns_not_initialized_async"], "timeout": null}]
- `bf-packaging-5a7d3386`: [{"file": "tests/test_requirements.py", "parsed": true, "passed": 5406, "failed": 0, "expected": 1487, "expected_passing": 1486, "expected_not_passing": ["tests.test_requirements.TestRequirementParsing::test_nonempty_arbitrary_version[===arbitrarystring , != 1.0]"], "timeout": null}]
- `bf-packaging-8c37b047`: [{"file": "tests/test_licenses.py", "parsed": true, "passed": 11, "failed": 0, "expected": 10, "expected_passing": 9, "expected_not_passing": ["tests.test_licenses::test_ascii_licenseref_preserves_spelling[licenseref-Kustom OR LICENSEREF-kUSTOM-LicenseRef-Kustom OR LicenseRef-Kustom]"], "timeout": null}]
- `bf-packaging-cf2cdf09`: [{"file": "tests/test_tags.py", "parsed": true, "passed": 238, "failed": 0, "expected": 235, "expected_passing": 234, "expected_not_passing": ["tests.test_tags.TestCPythonTags::test_no_abi3_in_threaded_interpreter[abis0]"], "timeout": null}]
- `bf-pendulum-754ed58a`: [{"file": "tests/duration/test_behavior.py", "parsed": true, "passed": 3, "failed": 0, "expected": 3, "expected_passing": 2, "expected_not_passing": ["tests.duration.test_behavior::test_deepcopy[duration0-expected0]"], "timeout": null}]
- `bf-rich-5a999f49`: SetupError: install failed: error: No interpreter found for Python 3.11 in managed installations

hint: A managed Python download is available for Python 3.11, but Python downloads are set to 'never'

- `bf-rich-f7aa3fb7`: SetupError: install failed: error: No interpreter found for Python 3.11 in managed installations

hint: A managed Python download is available for Python 3.11, but Python downloads are set to 'never'

- `bf-scrapy-0778a741`: [{"file": "tests/test_downloadermiddleware_redirect.py", "parsed": true, "passed": 79, "failed": 0, "expected": 55, "expected_passing": 54, "expected_not_passing": ["tests.test_downloadermiddleware_redirect.TestRedirectMiddleware::test_redirect_target_has_percent_encoded_number_sign"], "timeout": null}]
- `bf-scrapy-23abf7e1`: [{"file": "tests/test_utils_response.py", "parsed": true, "passed": 26, "failed": 0, "expected": 14, "expected_passing": 13, "expected_not_passing": ["tests.test_utils_response::test_inject_base_url[Doctype]"], "timeout": null}]
- `bf-scrapy-54da6c88`: [{"file": "tests/test_extension_throttle.py", "parsed": true, "passed": 43, "failed": 0, "expected": 15, "expected_passing": 14, "expected_not_passing": ["tests.test_extension_throttle::test_mindelay_definition[setting0-0]"], "timeout": null}]
- `bf-sqlglot-0c79658d`: [{"file": "tests/dialects/test_postgres.py", "parsed": true, "passed": 52, "failed": 0, "expected": 53, "expected_passing": 52, "expected_not_passing": ["tests.dialects.test_postgres.TestPostgres::test_array_query_constructor"], "timeout": null}]
- `bf-sqlglot-c891883e`: [{"file": "tests/dialects/test_risingwave.py", "parsed": true, "passed": 2, "failed": 0, "expected": 3, "expected_passing": 2, "expected_not_passing": ["tests.dialects.test_risingwave.TestRisingWave::test_heredoc"], "timeout": null}]
- `bf-werkzeug-eef696b1`: SetupError: install failed: error: No interpreter found for Python 3.11 in managed installations

hint: A managed Python download is available for Python 3.11, but Python downloads are set to 'never'

