# No-anchor prompts: flagged and rejected

74 tasks: every rejection, every writer-ambiguous answer, and every mechanical flag (multi-site fix, signature, homonyms, little to describe, reveals the target).

## bd-delete-03 (delete) - REJECTED

A property allows access to the incoming request associated with a server context. It currently throws an error when the context isn't within a request handling process. Remove this property, ensuring all tests still pass. This may require modifying the tests to no longer depend on accessing the request through this mechanism.

- violation: names the target `request`
- violation: names the target `Context`
- violation: names a function that must change: `Context`
- attempts: 2

## bd-move-03-na (move) - REJECTED

A function that determines the day of the week from a date is currently located in a utility module. I need to move this function to a new module specifically for date-related operations. Following the move, all uses of this function throughout the codebase – including tests, other modules, and string literals – must be updated to reflect the new module location. The original utility module should no longer define or re-export this function, but may import it from the new module if needed.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `week_day` (every word of it)
- attempts: 2

## bd-move-08-na (move) - REJECTED

A function exists that removes unique constraints from a database creation expression. It's currently defined in a file containing other transformation-related functions. I need to move this function into a new file dedicated to operations that have been moved from their original location. After moving it, I need to update all places where this function is used – including other code files, test files, type stubs, and even within strings – to point to its new location. The original file should no longer contain or re-export this function, but may import it if it still needs to use it.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `remove_unique_constraints` (every word of it)
- attempts: 2

## bd-signature-05 (signature) - REJECTED

A function determines if a given type is a generic type. Currently, the type being checked is passed as a positional argument. I need to modify this so the type must be passed using a keyword. This change needs to be applied to every place where the function is called throughout the project and its tests. All existing tests should continue to pass after this modification.

- flag: signature: the parameter name stays in the request
- violation: names the target `is_generic`
- attempts: 2

## bd-signature-06 (signature) - REJECTED

There's a function that determines if an object is a collection. Currently, you can pass the object to check as a regular argument. I need to modify this so that the object must be passed using a keyword argument. Update all calls to this function throughout the project and its tests to reflect this change, ensuring all tests still pass. The object being checked remains a required input.

- flag: signature: the parameter name stays in the request
- violation: names the target `is_collection`
- attempts: 2

## bf-aiohttp-0373445e (bugfix) - REJECTED

When sending a multipart form with a file part using a specific content transfer encoding, the received data is corrupted. The line endings are incorrect, and the encoded data differs from a single-pass serialization. It appears the encoding process doesn't handle chunked data correctly. Additionally, providing encoding details to the method that produces the byte stream results in a warning and has no effect. I expect the byte stream to be identical regardless of how the data is split for transmission.

- flag: multi-site fix: 12 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `as_bytes` (every word of it)
- attempts: 2

## bf-aiohttp-5d49a2be (bugfix) - REJECTED

The application currently limits the number of nested content encodings it will decode to two, to prevent denial-of-service attacks from deeply nested compression. This limit is too restrictive. The application should allow more nested encodings, but prevent unbounded decompression amplification. A decoder receiving data from another decoder must produce at least as much output as input, up to a maximum of 256 KiB of outstanding input. If a decoder cannot keep up, it should signal an error. I'm seeing test failures where a compressed stream ends prematurely and is incorrectly processed, and where chained decoders don't enforce input/output limits. I need the application to correctly handle and limit nested content encodings to prevent potential vulnerabilities.

- flag: multi-site fix: 4 functions
- scrubber warning: code-like token `KiB` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: a file path
- attempts: 2

## bf-aiohttp-6bc84990 (bugfix) - REJECTED

A user provides a cookie marked as 'Secure' with a request. If the connection isn't using encryption, the cookie should only be sent if the destination server is considered a trusted origin. Currently, even when a trusted origin is specified, these cookies are not being sent over non-encrypted connections. I need the application to correctly send these cookies to trusted origins, regardless of encryption.

- violation: names the target `_request`
- violation: names the target `ClientSession`
- attempts: 2

## bf-aiohttp-9332972c (bugfix) - REJECTED

The application stores cookies, and a user reports that cookies intended to be limited to the originating host are sometimes being sent to subdomains. These cookies should only be valid for the host they were originally set for, and not leaked to descendant domains. The application needs to correctly identify and restrict cookies to their intended host, using the domain, path, and name as identifiers. The application should ensure these restrictions are maintained even after cookie expiry or reloading.

- flag: multi-site fix: 8 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `host_only_cookies` (every word of it)
- violation: names the target `host_only_cookies` (every word of it)
- violation: names the target `host_only_cookies` (every word of it)
- attempts: 2

## bf-aiohttp-9df7b2bc (bugfix) - REJECTED

Currently, if a compressed response write is cancelled before completion, the server continues attempting to write to the connection, resulting in a corrupted response. I need the server to detect when a compressed write is cancelled and immediately close the connection, preventing further writes. The user should see a connection reset error instead of a corrupted response. This should happen even if the connection is lost during the cancellation.

- violation: names the target `write`
- violation: names the target `StreamWriter`
- attempts: 2

## bf-cattrs-5c5876e0 (bugfix) - REJECTED

I am using a tool that converts between Python objects and dictionaries. When I try to convert something into a special kind of dictionary called a `TypedDict` using the converter, and I provide input that is not a dictionary, the tool does not raise an error about the input type. Instead, it attempts to process the non-dictionary input as if it were a dictionary, which causes a different, less clear error message. I would like the tool to immediately raise an error indicating that a dictionary was expected when it receives non-dictionary input for a `TypedDict`.

- scrubber warning: code-like token `TypedDict` (not a repository name)
- violation: backticks
- attempts: 2

## bf-cattrs-64f6305f (bugfix) - REJECTED

When using a strategy to include subclasses with a tagged union, the system previously did not correctly handle generic parent classes. A user defining a tagged union with a generic parent class and subclasses would find that the system could not convert between the tagged union and the subclasses. Now, the system should correctly handle these generic parent classes, allowing conversion to work as expected.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `_include_subclasses_with_union_strategy` (every word of it)
- attempts: 2

## bf-fastmcp-00fd0af9 (bugfix) - REJECTED

When a tool is created from a function that returns `None`, the resulting tool incorrectly inherits the output schema from its parent tool. I expect that if a function returns `None`, the tool should have no output schema. This happens when using postponed annotations (like `from __future__ import annotations`). It also happens when the return type is explicitly annotated as `None`. I've verified this with a test case that defines a function returning `None` and then creates a tool from it.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `from_function` (every word of it)
- violation: names the target `from_tool` (every word of it)
- violation: backticks
- attempts: 2

## bf-fastmcp-022dcfeb (bugfix) - REJECTED

The application lists skills from a backend server. Currently, if the backend server returns a list of skills, the application attempts to validate each skill individually. However, if the backend server is older, it might not support the modern protocol needed for listing skills, and the application still attempts to query it, leading to unnecessary requests. Also, if the backend returns a page of skills that is not correctly formatted, the entire request fails. I need the application to avoid querying older backend servers for skills, and to handle invalid pages from the backend gracefully, logging a warning and continuing with the valid entries.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `_list_backend` (every word of it)
- attempts: 2

## bf-fastmcp-a0c97643 (bugfix) - REJECTED

The application sends cookie parameters to a backend service. Array cookie values are currently always sent as a single string with comma separation, and object cookie values are sent as alternating key/value pairs, also comma separated. I need the application to support the OpenAPI `explode` property for cookie parameters. When `explode` is true or omitted, array cookie values should repeat the parameter name for each element, and object cookie values should repeat the key/value pairs. When `explode` is false, arrays and objects should be serialized as comma separated values as they are now. Special characters within cookie values should be encoded so item boundaries stay clear. Nested arrays and objects should not be allowed.

- flag: multi-site fix: 4 functions
- scrubber warning: code-like token `OpenAPI` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- violation: a file path
- violation: copies text from the code: encoded so item boundaries stay
- attempts: 2

## bf-fastmcp-cf1aac13 (bugfix) - REJECTED

The application currently accepts objects that match a root-level JSON schema `const` or `enum` constraint, even if they don't fully conform to other schema rules like `properties` or `required`. I need to ensure that objects are validated against *all* schema constraints – including `const` and `enum` – *before* default values are applied or additional properties are considered. If an object doesn't match the `const` or isn't in the `enum`, a validation error should occur immediately, halting further processing. This applies to both simple objects and those defined recursively within the schema.

- flag: multi-site fix: 6 functions
- violation: backticks
- attempts: 2

## bf-fastmcp-fb06522f (bugfix) - REJECTED

The system stores authentication tokens in a cache to avoid repeatedly requesting them. Currently, if a token is provided with an expiration time in the past, the cache doesn't immediately remove it. A user might still see stale or invalid data for a short period after the token has expired. I need the system to immediately discard tokens that have an expiration time that is in the past, so the user always receives fresh data or is prompted to re-authenticate.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `TokenCache` (every word of it)
- attempts: 2

## bf-instructor-3a315b82 (bugfix) - REJECTED

When creating an audio object from a web address or a local file, the code checks if the file exists and has a supported format. Currently, it uses a check that can be disabled by a Python runtime flag, causing failures without any error message. I need the code to instead raise specific errors – a `ValueError` for invalid formats, and a `FileNotFoundError` if the file doesn't exist – so users always get informative feedback, even with runtime optimizations enabled.

- scrubber warning: code-like token `FileNotFoundError` (not a repository name)
- scrubber warning: code-like token `ValueError` (not a repository name)
- violation: names the target `from_path`
- violation: names the target `Audio`
- violation: names the target `from_url`
- violation: names the target `Audio`
- violation: backticks
- attempts: 2

## bf-instructor-7962b7ae (bugfix) - REJECTED

When I submit a batch of requests, sometimes the processing stops early, even if the generated content appears valid. I expect the processing to either complete fully or clearly indicate a failure, allowing me to adjust settings like the token limit and retry. Additionally, when saving the batch to a file, if a previous file exists, it should be preserved, and if there's an error during the saving process, the original file should remain unchanged. I've also noticed that a sampling parameter isn't being handled correctly for one of the providers.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `BatchRequest` (every word of it)
- attempts: 2

## bf-litestar-5916c7e8 (bugfix) - REJECTED

Currently, the application creates a new session and sets a session cookie for every request, even when the user doesn't have an existing session. This is not the intended behavior. I'd like the application to only create a session if the user provides a session cookie with their request. Also, if a request includes a session cookie but the session data is empty, the system should delete that session. Users expect sessions to be created only when a cookie is sent, and empty sessions linked to a cookie should be removed.

- violation: copies text from the code: a session cookie for every
- attempts: 2

## bf-litestar-686d14fc (bugfix) - REJECTED

The application allows defining parameters at the application level that apply to all routes. These parameters can have constraints, like minimum or maximum values. Recently, a feature was added to mark these parameters as 'documentation only'. When a parameter is marked as 'documentation only', its constraints should be included in the API documentation, but not enforced during request validation.

Currently, if a user defines an application-level parameter with constraints but *without* specifying a type (like string or integer), the application fails to start. The user expects to be able to define these parameters with constraints for documentation purposes only, even without a type annotation, as long as they are marked as 'documentation_only'. The application should allow this and include the constraints in the documentation without validating the parameter's value. Specifically, the process of determining the type information for a parameter should not require a type annotation if the parameter is marked as documentation only.

- scrubber warning: code-like token `documentation_only` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `_annotation_for` (every word of it)
- attempts: 2

## bf-litestar-6aa278b5 (bugfix) - REJECTED

When a route is defined inside an application with a base path, the automatically generated handler for HTTP OPTIONS requests shows an incorrect path. The path includes the application’s base path multiple times, instead of just once. For instance, with an application path of `/api` and a route of `/members`, the OPTIONS handler incorrectly reports the path as `/api/api/members` when it should be `/api/members`. This affects tools that use the OPTIONS handler to determine available routes.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- violation: a file path
- attempts: 2

## bf-litestar-90f5e710 (bugfix) - REJECTED

The application does not correctly process cookie information sent in requests. When a user sends multiple headers with the same name, only the cookies from the first header are used, causing others to be lost. This happens with newer versions of the HTTP protocol. Additionally, if a user’s session is stored across several cookies, it is not correctly reconstructed, leading to lost session data. The testing tools also combine repeated headers into a single value, which is invalid. I need the application to parse all headers with the same name, respecting the order they are sent, and to correctly handle sessions split across multiple cookies. The testing tools should send repeated headers as separate values.

- flag: multi-site fix: 4 functions
- violation: names the target `cookies`
- violation: names the target `ASGIConnection`
- violation: names the target `parse_request` (every word of it)
- attempts: 2

## bf-litestar-aea23e62 (bugfix) - REJECTED

The application now restricts the character encodings accepted for text data within multipart form submissions. Previously, any encoding name specified in the field’s header was used, which could cause performance problems or security issues with certain encodings. Now, only encodings explicitly configured in the application are allowed. Unsupported encodings result in a 400 error. If no encoding is specified, the text will be interpreted as UTF-8. Users submitting data with previously accepted, but now unsupported, encodings will need to adjust their requests.

- flag: multi-site fix: 9 functions
- violation: names the target `form`
- violation: names the target `Request`
- attempts: 2

## bf-litestar-d63becee (bugfix) - REJECTED

I'm seeing a problem where optional request parameters, specifically those declared as `Optional` or `Any` and not having a default value, are not handled correctly. Currently, if I don't provide a value for such a parameter in a request, the application doesn't raise an error at startup, but the handler receives a special value. I want to change this behavior so that the application raises an error during startup if an optional parameter without a default value is not provided. This applies to both direct handler parameters and layer parameters.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## bf-marshmallow-19ca8dce (bugfix) - REJECTED

Currently, when a user provides input to a schema that includes a field with a fixed value of `None`, the deserialization process does not accept `None` as a valid input. The user expects to be able to provide `None` as input, or no input at all, and have the field correctly deserialize to `None`. The current implementation forces the fixed value regardless of the input, even if it's `None`.

- violation: backticks
- attempts: 2

## bf-marshmallow-5761beab (bugfix) - REJECTED

When I define a nested field that extracts data from a child schema, and the child schema's field has no specified data key, the deserialization fails. I expect the extraction to work correctly even when the data key is missing from the child schema, falling back to using the field name. Currently, it seems like a missing data key causes an error during deserialization.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `_field_data_key` (every word of it)
- attempts: 2

## bf-marshmallow-902f99c4 (bugfix) - REJECTED

Currently, when a user provides a web address with only a fragment identifier, like one starting with `#`, the system incorrectly flags it as invalid. The user expects that web addresses with fragments are considered valid, even if they don't have a path component before the fragment. The system should accept URLs containing only a fragment after a domain name as valid input.

- violation: backticks
- attempts: 2

## bf-marshmallow-f07eadc8 (bugfix) - REJECTED

The application previously did not accept web addresses or email addresses that contained characters from languages other than English. A user entering such an address would receive a validation error, even if the address was technically valid. Now, the application should accept these internationalized domain names. Additionally, email addresses with hyphens at the beginning or end of the domain part should be considered invalid.

- violation: names the target `Email`
- attempts: 2

## bf-packaging-0efe21aa (bugfix) - REJECTED

When parsing a string that represents a requirement or a marker, if the string is invalid, the error message raised lacks specific information about the location of the error within the input. I need the error message to include details like the exact part of the string that caused the issue, the error message itself, and the starting and ending positions of the problematic section within the original string. This information should be accessible as attributes of the error object.

- flag: multi-site fix: 4 functions
- violation: names the target `InvalidMarker` (every word of it)
- violation: names the target `Marker`
- violation: names the target `InvalidRequirement` (every word of it)
- violation: names the target `Requirement`
- attempts: 2

## bf-packaging-71de7cb3 (bugfix) - REJECTED

Currently, the application rejects any pylock file with a lock version of 2 or greater. Users expect to be able to use pylock files up to, but not including, version 2. Specifically, prerelease versions of 2, like those including 'dev0', should also be rejected. The application should support files with lock versions less than 2, but raise an error for versions 2 and above, including any prerelease versions.

- scrubber warning: code-like token `dev0` (not a repository name)
- violation: names the target `_from_dict`
- violation: names the target `Pylock`
- attempts: 2

## bf-packaging-a03bde12 (bugfix) - REJECTED

I am using a tool that processes requirement strings. When I make a copy of a requirement, or load it from a pickled state, the behaviour around prerelease specifiers is not correct. Specifically, if a requirement has a specifier set with prereleases enabled, and I copy or unpickle it, the prerelease information is not always preserved. I expect that copying or unpickling a requirement should create a new, independent object with the same prerelease settings as the original. I have observed that the inner prerelease settings are sometimes lost or incorrectly applied after the copy or unpickle operation.

- violation: names the target `Requirement`
- violation: names the target `Requirement`
- attempts: 2

## bf-packaging-b1c439b0 (bugfix) - REJECTED

When a user defines a new class based on the existing metadata class and tries to create an instance by parsing metadata from either a dictionary of raw data or a formatted email string, the process fails. Instead, the system should successfully instantiate the new class and allow the user to convert the resulting object back into the original formatted string without data loss. The current behaviour prevents extending the metadata class and correctly processing custom metadata.

- violation: names the target `_write_metadata`
- violation: names the target `Metadata`
- violation: names the target `from_raw`
- violation: names the target `Metadata`
- attempts: 2

## bf-pendulum-071bf633 (bugfix) - REJECTED

When a date and time object is converted to a string, the output uses an unexpected character to separate the date and time parts. I expect a space instead. Additionally, creating a copy of a time duration does not produce an independent object with the same values. I expect a copied duration to be a distinct object with identical properties.

- flag: multi-site fix: 4 functions
- violation: names the target `DateTime` (every word of it)
- violation: names the target `Duration`
- attempts: 2

## bf-pendulum-0a884dd3 (bugfix) - REJECTED

When a user creates a copy of a date and time object that represents a time during a daylight saving time transition, the copy does not accurately reflect the original object's offset. The user expects that a deep copy of a date and time object, even one representing a time during a daylight saving time transition, will be a completely independent object with the same values, including the correct offset for the original time.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `DateTime` (every word of it)
- violation: names the target `DateTime` (every word of it)
- violation: names the target `DateTime` (every word of it)
- attempts: 2

## bf-pendulum-24ff0e58 (bugfix) - REJECTED

Currently, when a user requests the first, last, or nth day of a month, quarter, or year that falls on a specific day of the week, the calculation is affected by the system’s calendar settings. This means the results can change depending on how the calendar is configured. I need the application to consistently calculate these days based on a Monday-first week, regardless of the user's system calendar settings. The user expects these day-of-week calculations to be predictable and independent of external configurations. The application should internally use a consistent starting day for weeks when determining these dates.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `_first_of_month` (every word of it)
- violation: names the target `Date` (every word of it)
- violation: names the target `_last_of_month` (every word of it)
- violation: names the target `Date` (every word of it)
- violation: names the target `_first_of_month` (every word of it)
- violation: names the target `_last_of_month` (every word of it)
- attempts: 2

## bf-pendulum-599b44b1 (bugfix) - REJECTED

When working with dates and times in a timezone that has daylight saving transitions, calculating the start or end of a unit like 'minute', 'hour', 'day', 'month', or 'year' sometimes returns the wrong offset from UTC. Specifically, before a daylight saving transition, the calculated time should reflect the earlier time, and after the transition, it should reflect the later time. Currently, the offset is not always correct around these transitions.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `DateTime` (every word of it)
- attempts: 2

## bf-pendulum-754ed58a (bugfix) - REJECTED

Currently, when a duration is copied, the copy does not always accurately represent the original duration's components, especially when weeks are involved. For example, a duration of nine days is represented as one week and two days after copying. I expect that a copied duration should have the same values for all its components as the original duration, including weeks, months, days, etc. This applies to durations with any combination of these components.

- violation: names the target `Duration`
- attempts: 2

## bf-pendulum-78fdc33f (bugfix) - REJECTED

When adding a time period to a date and time, the result is incorrect when the time period spans a daylight saving time transition. For example, adding 24 hours to a date and time in a US Pacific timezone sometimes results in the wrong time. I expect the calculation to correctly account for the time change and produce the accurate resulting date and time.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `DateTime` (every word of it)
- attempts: 2

## bf-pendulum-98268671 (bugfix) - REJECTED

When a user asks to parse the string "now", the resulting datetime object does not respect any timezone that is specified in the parsing options. It always returns a datetime in UTC, even if a timezone is provided. I would like the parsing logic to correctly apply the timezone from the options when parsing "now", so that the returned datetime is in the desired timezone.

- violation: names the target `_parse`
- attempts: 2

## bf-pendulum-c811ecd8 (bugfix) - REJECTED

Currently, the application incorrectly calculates the week number within a month for certain dates, particularly towards the month's end. A user expects the week number to accurately reflect the calendar week the date falls into, with the first day of the month always belonging to week one. The calculated value is off for some dates, leading to inaccurate reporting and display of monthly week information.

- violation: names the target `week_of_month`
- violation: names the target `Date`
- attempts: 2

## bf-pydantic-141c1e3d (bugfix) - REJECTED

When creating a JSON representation of a nested data structure, the schema for a child structure is sometimes generated with the incorrect mode. If a parent structure is configured to generate schemas for validation, the child structure's schema should also be created for validation. Currently, it appears the child schema is sometimes generated as if it were for serialization instead. This causes problems when validating data against the combined schema, as the child's structure doesn't match expectations. The user expects the child structure's schema to reflect the mode set on the parent structure.

- flag: multi-site fix: 16 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- violation: names the target `GenerateJsonSchema` (every word of it)
- attempts: 2

## bf-pydantic-ai-0e8f2a83 (bugfix) - REJECTED

Some automated systems use labels to categorize issues and pull requests. Currently, a label indicating a specific workflow is identified as `agentic-workflows`. This label has been updated to `area:agentic-workflows`. Consequently, the automated systems are failing to correctly identify these issues, impacting processes like incident management and cleanup. I need the systems to recognize and process issues labeled with `area:agentic-workflows` instead of the previous label.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## bf-pydantic-ai-26af64a2 (bugfix) - REJECTED

The system provides a list of available tools to a user. Sometimes, while the system is retrieving this list, the available tools on the server change. Currently, the system caches the tool list, and if a change happens during retrieval, the user receives an outdated list. I need the system to ensure that if the tool list changes while it's being fetched, the user still gets a consistent view – either the old list or the new one – but not a mix of both. The system should not cache a stale list of tools after a change notification.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `list_tools` (every word of it)
- attempts: 2

## bf-pydantic-ai-fc9eb310 (bugfix) - REJECTED

The application stores conversation history, and a capability can trim or rewrite it. Currently, when a capability modifies the history, the storage keeps all messages, including the original ones and any summaries or rewrites added by the capability. I want to change this so that when a capability modifies the history, the storage only keeps the final, modified version of the history. This means that if a capability summarizes a portion of the conversation, the summary should replace the original messages in the stored history, and the storage should not retain the original messages. I want to ensure that the storage accurately reflects the current state of the conversation as seen by the model, and that subsequent runs operate on the trimmed or rewritten history.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `ConversationStore` (every word of it)
- attempts: 2

## bf-rich-59b1aca6 (bugfix) - REJECTED

I am seeing that when text containing a mix of single and double width characters is wrapped to fit a certain width, some characters are missing from the output. For example, Japanese text combined with numbers and English letters doesn't wrap correctly, and characters disappear. I expect the text to be wrapped so that it fits within the specified width without losing any characters, even if it means breaking words at character boundaries. The process of splitting the text into lines should handle double-width characters correctly, ensuring they are fully displayed and don't cause characters to be cut off or omitted.

- violation: names the target `words`
- attempts: 2

## bf-scrapy-23abf7e1 (bugfix) - REJECTED

When a user asks the application to open a webpage in a browser, the base URL is not always handled correctly. If the webpage already has a base tag, even if commented out, it is replaced. If there is no head tag on the page, a base tag is not added at all. The user expects the application to either keep any existing base tag, or to add a new one inside the head tag if one exists, or before the content of the head if there is no head tag.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `open_in_browser` (every word of it)
- attempts: 2

## bf-sqlglot-0a27bf8a (bugfix) - REJECTED

When creating a view with the `DEFINER` clause, the parser sometimes fails to correctly interpret the definer if it's not a simple identifier. Specifically, strings enclosed in quotes or the keyword `default` are not parsed as the definer. I expect the parser to accept strings and the `default` keyword as valid definer values, just like it handles identifiers. This impacts the creation of views with specific security contexts.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## bf-sqlglot-70a5027e (bugfix) - REJECTED

The system currently struggles to translate certain aggregate functions with filters into valid Doris SQL. Specifically, when a query includes an aggregate function like COUNT, SUM, or AVG combined with a filter condition, the generated SQL is incorrect or raises an error. Users expect the system to correctly rewrite these queries to be compatible with Doris syntax, or to indicate that the feature is unsupported. The issue appears when the filter is applied to a simple aggregate like COUNT(*). The system attempts to handle these filters but fails in certain cases, leading to invalid SQL or errors.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `filter_sql` (every word of it)
- attempts: 2

## bf-sqlglot-b1528534 (bugfix) - REJECTED

When I use the unnest operation with the offset option, the generated SQL for one specific database system includes an extra subquery that I don't expect. I want the generated SQL to directly select the unnested value and the calculated offset without wrapping them in an unnecessary subquery. Currently, it looks like the unnested value and offset are being placed inside a subquery, which isn't ideal for compatibility or readability.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `unnest_sql` (every word of it)
- attempts: 2

## bf-werkzeug-eef696b1 (bugfix) - REJECTED

When a user sends a request with a body that is intended to be JSON, but the request does not indicate it is JSON in the headers, the application currently responds with a general error. I'd like it to respond with a more specific error indicating that the request's format is not supported. This happens when attempting to parse the request body as JSON. The user currently receives a generic error, but a more descriptive error would be more helpful.

- violation: names the target `on_json_loading_failed`
- violation: names the target `Request`
- attempts: 2

## p3-hidden-09-na (rename_hidden) - REJECTED

A central component that manages agent execution needs to be renamed. Currently identified by its role, it should be called `Conduit`. Update every instance of this component's usage throughout the code – in function calls, variable assignments, and tests – to reflect this new name. Ensure all references are changed and no old names remain. The component has properties that define its behaviour and an asynchronous method that executes the agent's logic. All references to this component, including those within tests, must be updated to use `Conduit` consistently.

- violation: names a function that must change: `agent_to_a2a`
- violation: names a function that must change: `name`
- violation: backticks
- attempts: 2

## p3-hidden-10-na (rename_hidden) - REJECTED

There's a class used to hold event data. Currently, its name is causing conflicts with other parts of the project. I need to rename this class to 'Conduit'. This change must be applied consistently throughout the codebase – wherever the class is instantiated, passed as an argument, or otherwise referenced, including in tests and type hints. Ensure all uses of the old name are replaced with 'Conduit', and that all tests still pass after the change.

- flag: little to describe: no docstring and at most 3 body lines
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `Data`
- attempts: 2

## bd-delete-05 (delete)

There is a function that attempts to convert a version string into a structured version object. If the input is already a structured version, it's returned as is. If the input is a string, it tries to parse it; if parsing fails, it returns nothing. Remove this function, ensuring that all existing tests continue to pass after the removal. It seems like other parts of the code might be calling this function to ensure version compatibility.

- flag: homonyms: `_coerce_version` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-delete-10 (delete)

There is a utility function that takes a datetime object and returns its ISO8601 string representation. This function is no longer needed. Remove it from the codebase, ensuring that all existing tests continue to pass after the removal. I need help identifying where this function is used so I can update the calling code if necessary, but I don't know what the calling code is.

- flag: writer: ambiguous (I don't know where the function is called, so I cannot describe the change without naming it.)
- scrubber warning: code-like token `ISO8601` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-signature-01 (signature)

The code currently accepts a data item as a positional argument when adding a new part to a multipart message. Change this so that the data item must be passed using its name. Update all places where this data item is passed to reflect this change, ensuring that existing tests continue to pass after the modification. This will enforce a more explicit way of providing the data item.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-signature-02 (signature)

There is a function that accepts a locale identifier as input. Currently, the identifier can be passed as the first argument. I need to modify this so that the identifier must be passed using its name. This change should be applied to every place where the function is called. The application should continue to function as before, and all existing tests must still pass. The identifier is still a required input.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-signature-03 (signature)

A function that converts a datetime-like object to a different timezone currently accepts the target timezone as either a positional or keyword argument. Modify this so the timezone argument must always be specified using a keyword. Update all call sites of this function to use the keyword argument, and verify that all tests still pass. The timezone argument remains mandatory.

- flag: signature: the parameter name stays in the request
- attempts: 2

## bd-signature-04 (signature)

Currently, a function accepts a required argument that specifies the kind of object it operates on. This argument can be passed either as a positional or keyword argument. I need this argument to *only* be passed as a keyword argument. This means any place where it is currently passed without explicitly naming the argument needs to be updated to include the argument's name. Ensure all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- attempts: 1

## bd-signature-08 (signature)

The code currently accepts a string message when finalizing an error collection. This message is used when raising an exception group. I need to modify the code so that this message must be passed by name, using the syntax message=... in every call. The message is a required parameter, so it must still be provided. Update all places where this message is passed to reflect this change, including any tests, ensuring all tests continue to pass after the modification.

- flag: signature: the parameter name stays in the request
- attempts: 2

## bf-aiohttp-79128334 (bugfix)

The application currently allows a potentially unlimited number of small, compressed data segments within a stream, such as a WebSocket message or HTTP chunk. This can lead to excessive memory usage and potential denial-of-service vulnerabilities. Users expect a limit on the number of these segments to prevent resource exhaustion. The application should enforce a maximum number of compressed members that can be processed within a single stream, raising an error if this limit is exceeded. The limit should apply to the entire stream, not just individual chunks or messages.

- flag: multi-site fix: 6 functions
- scrubber warning: code-like token `WebSocket` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-aiohttp-dea24897 (bugfix)

The application sometimes fails with a cancellation error when writing data to a connection after a timeout or interruption. A user might be in the middle of an operation, like submitting a form or uploading a file, and the application unexpectedly fails. The application should handle these cancellations gracefully, ensuring that subsequent write operations on the same connection do not also fail. It should continue to function normally after recovering from the cancellation.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-arrow-403c29fd (bugfix)

The application sometimes returns an incorrect time when shifting dates and times, specifically around daylight saving time transitions. For example, shifting a time forward by one hour near the spring forward transition results in the wrong hour being calculated. I expect the time to be correctly adjusted, accounting for daylight saving time. The application should handle these transitions properly and return the expected time.

- flag: multi-site fix: 4 functions
- attempts: 1

## bf-fastmcp-c53e9a85 (bugfix)

Applications registered using a client-controlled document are sometimes granted broader permissions than the server administrator intends. Currently, requested scopes in the document are passed directly to the authorization server, even if those scopes are not permitted by the server’s configuration. The user expects that the server will enforce a list of allowed scopes, and only grant permissions within that list. The component responsible for handling these documents should check requested scopes against a server-defined allowlist, and only forward the overlapping scopes. If no requested scopes are allowed, the authorization process should fail. A new configuration option has been added to control the allowed scopes, and a function added to enforce this restriction.

- flag: multi-site fix: 6 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-fastmcp-e4be5488 (bugfix)

The user is using a feature where the system scans a directory for code and makes it available. When this scanning happens repeatedly (with a setting enabled to do so), the system is not correctly handling changes to the code. Specifically, if a file is modified, the system doesn't always pick up the new version, and old versions of components can linger. Also, modules that were loaded by the application before the scanning started are being re-imported during the scan, which is not the intended behavior. The user expects that when the scanning happens repeatedly, the system will always use the latest version of the code and that existing application imports will remain unchanged.

- flag: multi-site fix: 9 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-instructor-ee3fa1cf (bugfix)

When initializing a client for a language model provider, the requested mode is not being passed through to the underlying client. For example, when a specific mode is selected, it isn't included in the arguments used to create the client. This means the client isn't configured to use the desired output format. I need the code to ensure that the selected mode is correctly passed to the underlying client initialization, so the client uses the requested mode.

- flag: multi-site fix: 7 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-litestar-081f2cf9 (bugfix)

A middleware component that protects against cross-site request forgery currently determines which routes to skip based on the URL a user requests. This makes it difficult to exclude routes that include variables in their address, as the exclusion needs to match the exact, resolved URL. I need the component to also support excluding routes by matching against the route's defined pattern, at application startup. The existing method of excluding based on the requested URL should remain functional. The configuration has been updated to include a new option for this template-based matching.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-litestar-b8c14912 (bugfix)

The user sees that when a request body is defined only within a dependency provider, the data is not correctly decoded using the defined DTO. Instead, the raw data is received. The user expects the DTO to always be used for decoding the request body, regardless of where the body is declared.

- flag: multi-site fix: 8 functions
- attempts: 1

## bf-packaging-491af5d5 (bugfix)

When a user combines multiple environment constraints with 'and' or 'or', the resulting string representation becomes deeply nested with parentheses. For example, a long chain of constraints results in a string with many levels of parentheses. Users expect that combining multiple constraints with the same operator should produce a flat string without unnecessary nesting. This is especially important for long chains as it impacts readability and potentially performance when serializing or comparing the combined constraints.

- flag: multi-site fix: 4 functions
- attempts: 2

## bf-pydantic-ai-0a6aca75 (bugfix)

The system flags open issues with a 'priority' label if they haven't had activity for a certain number of days. The activity considered includes updates to the priority label itself, actions by maintainers, or updates to open pull requests that reference the issue. The system posts a comment on the issue when it's been inactive for the defined period, but it doesn't post again if a maintainer acts on the issue. 

Currently, the system sometimes posts multiple comments on the same issue if the inactivity window resets multiple times. I need the system to only post one comment per window, and to avoid reposting if a maintainer has already responded. It should also correctly identify when an issue is no longer eligible for a comment due to recent activity.

- flag: multi-site fix: 8 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-scrapy-54da6c88 (bugfix)

The documentation states that a response status code of 999 indicates throttling, and suggests adjusting the download speed or using download slots to resolve it. However, the documentation also describes an older way to control how many requests happen at once, which is now discouraged in favor of a different setting. When a spider uses the older setting, a warning message appears, but it's still used instead of the new setting. I've noticed that the documentation for download slots now refers to a specific configuration setting directly, rather than relying on a value defined within the spider itself. I'm seeing that a value defined within the spider to control download speed is no longer respected when using the configuration setting for download slots. I expect the documentation to accurately reflect the current behaviour, and that the spider's speed setting is not used when the configuration setting is active.

- flag: multi-site fix: 11 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-sqlglot-c891883e (bugfix)

I am seeing issues with how the SQL parser handles dollar-quoted strings, also known as heredoc strings. Currently, the parser is too restrictive about what characters are allowed in the tag portion of the string. For example, a string like $1aSELECT x + 1$1a is not being parsed correctly, and is instead being split into multiple tokens. I expect the parser to correctly identify the entire string as a single heredoc string, even if the tag contains alphanumeric characters. The parser should also correctly handle cases where the tag starts with a digit.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-sqlglot-e35d4651 (bugfix)

When a user tries to extract the day of the week or day of the year from a timestamp with a time zone, the system currently does not handle this correctly. The user expects to be able to extract these values, but the system fails to do so, and does not provide a helpful error message. Additionally, the system does not correctly infer the data type of the extracted values in certain cases. It should handle these extractions and provide a warning if the time zone is session dependent.

- flag: multi-site fix: 5 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-sqlglot-f0c46bb2 (bugfix)

When a user provides a query with a specific type of join that unpacks an array, the system fails to correctly interpret table aliases used within that join. This results in parsing errors and prevents the creation of certain types of views that rely on this join type. The user expects queries with these array-unpacking joins and table aliases to be parsed without errors, and to be able to define views using them.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
