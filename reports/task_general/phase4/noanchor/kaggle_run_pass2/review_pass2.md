# No-anchor prompts: Pass 2

53 of 53 target tasks rewritten (48 accepted), relaxed scrubber (class names banned only as written), at most 3 tries.

## bd-signature-05 (signature) - REJECTED

There's a function that identifies whether a type is a generic type. Right now, it accepts the type being checked as its first argument, and you can provide it either by position or by explicitly naming the parameter. I need to change it so that the type must *always* be provided by explicitly naming the parameter 'type'. This means updating every call to this function across the codebase and tests. A user should receive an error if they try to pass the type without using 'type='.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request
- violation: names the target `is_generic`

## bd-signature-06 (signature) - REJECTED

There's a function that identifies collection types. Right now, it accepts the item to check as a regular argument. I want to modify it so that the item *must* be passed using a keyword. This means all calls to this function need to be updated to explicitly name the item being checked. The function's behavior should remain unchanged, and all existing tests should still succeed. The item being checked is still a required input.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request
- violation: names the target `is_collection`

## bf-litestar-6aa278b5 (bugfix) - REJECTED

When I define routes inside an application that has a base path, OPTIONS requests to those routes sometimes fail with CORS errors. The system seems to be building the allowed paths for these requests incorrectly, repeating the application's base path. For example, if my application is at `/api` and I have a route at `/members`, the server incorrectly thinks requests are only allowed from `/api/api/members` instead of the correct `/api/members`. I expect OPTIONS requests to succeed if the origin matches the application and route.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- violation: backticks
- violation: a file path

## bf-pydantic-ai-fc9eb310 (bugfix) - REJECTED

When a conversation history is shortened by a tool, the full original history is saved, and the changes are applied on top. I've noticed that if a tool summarizes some of the conversation, the summary appears at the end of the stored history, instead of replacing the original messages it summarized. This results in the stored conversation containing both the original, longer messages and the summary. I would expect the summary to appear in place of the messages it replaced, so the stored history accurately reflects the shortened version.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions
- violation: names the target `result` (every word of it)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## p3-hidden-09-na (rename_hidden) - REJECTED

The core component responsible for processing user requests and generating responses is being updated with a new internal name. Currently, the system uses one term to identify this component, but it should be consistently referred to as `Conduit` from now on. This requires updating all internal references to this component – wherever it’s called upon or its results are used, including the automated tests that verify its functionality. A user interacting with the system should experience no change in behavior; the system should continue to respond to their requests as expected.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- violation: names a function that must change: `name`
- violation: backticks

## bd-delete-03 (delete)

Within a server context, there's a way to access details about the current interaction. Currently, if you try to use this context information when no interaction is actively happening, an error message appears to the user. I need to remove the ability to access this interaction detail entirely, but all server functionality and tests must continue to work as before. The tests might need to be updated to not expect this information to be available.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bd-move-03-na (move)

A calculation determines a numerical representation of a date's position within the week. Currently, this calculation resides in a general utility module. I need to move this calculation into a new, dedicated module for similar operations. After the move, all uses of the calculation – including tests, other modules, and any string-based references – must be updated to reflect the new module location. The original module should no longer define or re-export this calculation, but may import it from the new module if it still needs it. Users expect date-related operations to continue functioning correctly after this change.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bd-move-08-na (move)

When defining a new database table, a specific operation prevents the creation of columns that enforce data distinctness. This operation is currently located with other database schema modification tools. I need to move this operation to a new file intended for operations that have been reorganized. After moving it, update all places where this operation is used – including within tests, other modules, and string literals – to import it from the new file. The original file should no longer contain or re-export this operation, but may import it if it still needs to use it. All tests must continue to pass after this change.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-aiohttp-0373445e (bugfix)

When submitting a form with files using a specific encoding method, the data sent over the network is not formatted as expected, causing issues with processing it on the receiving end. I expect the data sent to be identical, regardless of whether it's sent immediately or collected in memory first. The problem appears when the file content is provided as a stream, and the encoding process handles long lines of data. The submitted form fails to be processed correctly.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 12 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-aiohttp-5d49a2be (bugfix)

When a server sends a response with multiple content encodings (like gzip within deflate), the application currently only processes up to two layers of compression. Users sometimes experience errors when receiving responses with more than two encodings, but the error message doesn't clearly explain why. Specifically, if one compression layer doesn't produce enough output for the next layer to proceed, the decompression process can stall indefinitely, and no data is delivered to the user. The documentation also doesn't explain this limitation or the potential for stalled decompression. I need the documentation updated to explain that multiple layers of compression are supported up to a limit, and that each layer must produce output for the next to work. The error message should also be improved to indicate that a stalled decompression process is a possible cause of the error.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-aiohttp-6bc84990 (bugfix)

A user might provide some information to a website that's intended to be sent securely. However, if the website address isn't explicitly allowed, that information isn't sent at all. The user expects that information to be sent to the website even when using a regular, non-secure connection, if they've indicated it's okay to do so. I've added a way to tell the system which website addresses are considered safe for this purpose, and now the information is being sent as expected in test cases. I need to understand why a user might have experienced this issue before.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected

## bf-aiohttp-9332972c (bugfix)

A website's session information sometimes behaves unexpectedly. A user might set a preference on a domain, like 'example.com', and that preference should not automatically apply to subdomains, such as 'sub.example.com'. However, after a period of inactivity, the website appears to forget this restriction, and the preference unexpectedly becomes available on the subdomains. The user expects that once a preference is limited to a specific domain, it should remain limited to that domain even after some time has passed, and not unexpectedly propagate to subdomains.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 8 functions

## bf-aiohttp-9df7b2bc (bugfix)

When a user sends a large amount of data for compression and then stops sending data before the process finishes, the received data is incorrect. The user expects that if they interrupt sending data during compression, the connection will be closed and they will receive an error indicating they can no longer send data. Currently, the connection may hang open, or the user receives a damaged file. This needs to happen regardless of whether the interruption occurs during the first data transmission or a later one.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-cattrs-5c5876e0 (bugfix)

I am using a library to convert between Python objects and dictionaries. When I try to convert something into a special kind of dictionary, and I provide input that is not a dictionary, I receive a generic error message. I expect to receive a more specific error message indicating that a dictionary was expected. This happens when a detailed validation feature is turned on.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-cattrs-64f6305f (bugfix)

A user working with complex data structures that inherit from other structures, and are represented as a combination of different possible types, was experiencing issues. The system would fail to correctly convert data between its original form and a dictionary-like representation when the parent structure used type hints. The user expects the system to accurately translate data regardless of whether the parent structure defines generic types, allowing data to be both created from and converted to dictionaries without errors.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-fastmcp-00fd0af9 (bugfix)

When creating a new operation from an existing one that produces no data, the new operation unexpectedly shows a data structure definition. I would expect an operation that produces no data to have no defined data structure. This issue occurs when the original operation is defined using a modern type hinting style. A user creating a chain of operations will see an incorrect data structure for the final operation when it should be absent.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-fastmcp-022dcfeb (bugfix)

When the application tries to show available skills, sometimes it fails to connect to the source of the skill information. If the source is an older version, nothing appears in the list. If the source provides skill information in an unexpected format, the application stops working. I need the application to avoid trying to get skills from older sources, and to show as many valid skills as possible, skipping any that are badly formatted, and logging a message when it does so. If the entire response from the source is unreadable, the application should report a general error.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-fastmcp-a0c97643 (bugfix)

The application sends cookie data to a backend service. Currently, if a cookie value is an array or object, all the items are combined into a single string separated by commas. I need the application to support a setting that controls how these complex cookie values are sent. When the setting is enabled or not specified, each item in an array should be sent as a separate cookie with the same name, and each key-value pair in an object should be sent as a separate cookie. When the setting is disabled, the current comma-separated format should be used. Characters within cookie values that could be misinterpreted as separators should be encoded to ensure correct parsing. Users currently see all array and object cookie values mashed together in one string, and they expect a more structured format when the setting is enabled.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-fastmcp-cf1aac13 (bugfix)

When a user provides data that is supposed to match a specific, pre-defined object or a limited set of allowed objects, the application sometimes accepts data that includes extra, unexpected information. The user expects the application to only accept data that exactly matches the pre-defined object or one of the allowed objects, rejecting anything with additional fields. Currently, the application appears to be checking the required information *after* potentially adding default values or allowing extra data, which isn't the desired behavior. I need the application to verify the provided data against the allowed options first, before doing anything else.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 6 functions

## bf-fastmcp-fb06522f (bugfix)

The system stores authentication tokens in a cache to avoid repeatedly requesting them. Currently, if a token is provided with an expiry time in the past, the cache doesn't immediately remove it. This means a user might still be considered authenticated even after their token has expired, leading to unexpected access. I need the system to recognize expired tokens and remove them from the cache immediately upon retrieval, so the user is prompted to re-authenticate.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-instructor-3a315b82 (bugfix)

Currently, if an invalid audio file is provided, or a file cannot be found, the application doesn't always report an error to the user. Sometimes it continues as if nothing is wrong. I need the application to always clearly inform the user when it encounters an issue with an audio file's format or location, so they understand why the operation failed and can correct the problem. The user expects a descriptive error message in these cases.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-instructor-7962b7ae (bugfix)

When creating a batch of requests, if a request fails to serialize to a file, the existing file should not be overwritten or corrupted. Instead, the previous contents of the file should be preserved. Also, when processing requests with an Anthropic provider, if the generated response reaches the maximum token limit, an error should be returned indicating an incomplete output. The error should include the request's identifier and the raw response data. Finally, when submitting requests to the Anthropic provider, if the temperature parameter is not set, it should be omitted from the request, but if a numeric value, including zero, is explicitly provided, it should be included.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-litestar-5916c7e8 (bugfix)

The application currently creates a new session and sends a session cookie with every response, even when one isn't needed. A user might see unnecessary cookies being set in their browser. I need the application to only create session data and send a cookie when the user already has a session cookie. Also, if a user has a session cookie but no session data is associated with it, that session should be deleted. The user expects session data and cookies to only be created when they initiate a session, and for unused sessions to be cleaned up.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-litestar-686d14fc (bugfix)

When a parameter is defined for all routes, and no data type is specified for it, the application doesn't enforce any rules about the parameter's value. A user expects that if they define a rule for a parameter that applies to all routes, the application will check that the rule is valid and raise an error if it isn't. Instead, the application accepts the configuration without complaint, and the rule is never enforced. I want the application to reject configurations where a parameter applying to all routes has no data type defined.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected

## bf-litestar-90f5e710 (bugfix)

A user’s session data can be lost when connecting through newer network protocols. When a user sends multiple headers containing small pieces of information about their login status, the application only appears to read the first one, and ignores the rest. Similarly, the testing tools are combining multiple instances of the same header into a single, invalid header. A user expects all pieces of information sent in multiple headers to be correctly received, and for their session to be maintained across connections using modern network standards. The testing tools should accurately reflect the headers sent, without modification.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions

## bf-litestar-aea23e62 (bugfix)

Users submitting data with text parts are now receiving errors. They expect the application to handle text encoded in different ways, but now it rejects submissions if the encoding isn't one of a limited set. Specifically, the application returns a 400 error for encodings beyond a default list including UTF-, ASCII and ISO. I need to investigate why the application is now restricting the accepted text encodings in these submissions, and how to broaden the range of supported encodings.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 9 functions

## bf-litestar-d63becee (bugfix)

When I define an optional input to a route handler or a dependency, meaning it can be left out of the request, and I don't provide a default value, the application fails to start. I expect the application to start successfully and handle the case where the input is missing. Instead, I get an error during startup. This happens when the input is defined as accepting any type or a type that can be absent, and it's marked as not strictly required. It seems like the system now needs a default value for optional inputs even if they aren't mandatory.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions

## bf-marshmallow-19ca8dce (bugfix)

When a user defines a schema with a field that always has a specific value of nothing, providing any input for that field during data loading doesn't result in nothing being returned. Instead, the input is ignored, and the field always returns the predefined value of nothing. Users expect that if they provide nothing as the input for this field, the loaded data should also have nothing in that field. This should also happen when no input is given for the field.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-marshmallow-5761beab (bugfix)

When I define a nested structure where I'm extracting a specific part of a contained object, and that part is identified by an empty identifier, the process of converting a dictionary into a more complex object fails. I expect the system to still be able to find the correct information within the contained object using the name of the part if no identifier is provided. Currently, it seems to ignore that part of the contained object altogether during the conversion.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-marshmallow-902f99c4 (bugfix)

When a user enters a web address that only includes a domain name followed by a fragment identifier – like an address pointing to a specific section within a page – the system incorrectly flags it as invalid. The user expects that addresses with these section identifiers are acceptable, even if they don’t specify a particular page or file path.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-marshmallow-f07eadc8 (bugfix)

The application previously rejected addresses containing non-English characters in the domain part. A user trying to submit an email address or web address with such characters would receive a validation error. Now, the application should accept these addresses as valid, as long as they follow standard domain name rules. For email addresses specifically, domains with hyphens at the beginning or end of the non-English domain part should still be flagged as invalid.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-packaging-0efe21aa (bugfix)

When a user provides an incorrectly formatted marker or requirement, the error message doesn't pinpoint the exact location of the problem within the input. Currently, the user only receives a general error message. I want the system to provide more precise feedback, indicating the specific part of the input string that caused the error. This includes the original input string, and the starting and stopping positions of the problematic section within that string. This detailed error information should also remain consistent when the error is saved and loaded later.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions

## bf-packaging-71de7cb3 (bugfix)

Currently, the application only accepts pylock files with a lock version between 1.0 and 2.0, exclusive of 2.0. Users expect to be able to use pylock files with lock versions up to, but not including, the first release candidate of version 2.  Specifically, versions like 2.0.dev0, 2.0a1, and 2.0rc1 should be considered unsupported, and an error should be raised when attempting to load them. The application should allow pylock files with lock version 1.999 but reject 2.0.0.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- scrubber warning: code-like token `dev0` (not a repository name)

## bf-packaging-a03bde12 (bugfix)

I am using a tool that processes requirements strings. When I make a copy of a requirement, or load it from a pickled state, the behaviour around pre-release versions of packages is incorrect. Specifically, if a requirement has a specifier that allows pre-releases (like '>=1.0rc1'), the copy or loaded requirement does not always correctly preserve this setting. I expect that copying or loading a requirement should create a new requirement with the same pre-release settings as the original. I have observed that the internal representation of the requirement's specifiers is not being correctly updated during the copy or load process, leading to incorrect filtering of versions.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected

## bf-packaging-b1c439b0 (bugfix)

When a user defines a new type of package metadata by creating a class that builds upon the existing metadata functionality, and then tries to create an instance of this new type from existing package information, the process fails. The user expects to be able to successfully create the new metadata type and then accurately recreate the original package information when converting it to a standard text format. Instead, the creation process encounters an error.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-pendulum-071bf633 (bugfix)

When a date and time object is converted to text, the date and time parts are joined with the letter 'T' instead of a space. This makes the output look incorrect. I need the text output to show a space between the date and time, as is standard.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-pendulum-0a884dd3 (bugfix)

When I create a copy of a date and time object that represents a specific point in time with a timezone, the copy sometimes has an incorrect offset from UTC. I expect the copy to represent the exact same moment in time, including the correct offset, as the original. This happens particularly around timezone transitions.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-pendulum-24ff0e58 (bugfix)

A user trying to determine a date within a period – like a month, quarter, or year – that corresponds to a particular day of the week is getting results that vary depending on their system’s calendar configuration. For example, a date calculated as being on a certain weekday in one month might be different when viewed in another month, even if the settings within the application haven't changed. The user expects to consistently get the correct date for a given weekday within a period, independent of their system’s calendar settings, with the week always starting on a Monday.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions

## bf-pendulum-599b44b1 (bugfix)

When working with dates and times in a timezone that has daylight saving transitions, calculating the start or end of a unit like 'minute', 'hour', 'day', 'month', or 'year' sometimes returns the wrong offset from UTC. Specifically, before a transition, the offset is correct, but after the transition, the offset is incorrect. I need the calculations to consistently return the correct offset, taking into account whether the transition has occurred for the given date.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-pendulum-754ed58a (bugfix)

Currently, when a duration is copied, the copy doesn't always represent the same time span as the original, especially when weeks are involved. For example, a duration of nine days is represented as one week and two days after copying. I expect that a copied duration should be an exact replica of the original, preserving all components like weeks, months, and days without any unexpected conversions or rounding.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected

## bf-pendulum-78fdc33f (bugfix)

When a user adds a time duration to a specific date and time, and that addition results in a date that falls within a daylight saving time transition, the calculated date and time is incorrect. For instance, adding a full day sometimes shifts the time by an unexpected amount. The user expects the resulting date and time to be accurate, with daylight saving time changes properly applied during the calculation.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected

## bf-pendulum-98268671 (bugfix)

When a user asks to interpret the string "now" as a datetime, the resulting datetime object always appears in UTC, even if the user provides timezone information. I would like the interpretation to respect the user-provided timezone, so the resulting datetime is in the correct timezone. For example, if the user specifies a timezone, the result should be in that timezone.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected

## bf-pendulum-c811ecd8 (bugfix)

A user observes that the calculated grouping of days, based on a seven-day cycle, is inaccurate for dates towards the end of a calendar period. Specifically, dates near the end of a period sometimes appear to belong to a later grouping than expected. The user expects the grouping to correctly reflect the position of the date within the current period, with the final days of the period assigned to the appropriate grouping. The calculation needs to be adjusted to provide accurate results for all dates.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-pydantic-141c1e3d (bugfix)

When I create a description of data using a parent structure that's configured to prioritize strictness in its description, and this structure contains a nested structure without its own strictness setting, the nested structure's description isn't as strict as I expect. Instead, it appears to use a more permissive setting. I want the nested structure to inherit the strictness setting from the parent structure, so the overall description consistently reflects the desired level of validation.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 16 functions

## bf-pydantic-ai-0e8f2a83 (bugfix)

Some automated systems categorize issues and pull requests using labels. Currently, when a problem related to agent workflows is opened, the system doesn't always recognize it correctly. The system expects these problems to be marked with a specific label that begins with 'agentic-workflows'. However, the label has been updated to start with 'area:agentic-workflows'. As a result, the system misses these issues, and they aren't processed as expected. Please update the system to correctly identify issues marked with the new label.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-pydantic-ai-26af64a2 (bugfix)

The system provides a description of available capabilities to a user. Sometimes, while the system is providing this description, the available capabilities on the server change. Currently, the system caches this description, and if a change happens during the process, the user receives an outdated description. I want the system to ensure that if the available capabilities change while the description is being fetched, the user still gets a consistent view, even if it means receiving the initial, potentially stale, description and then a subsequent updated one. The user should not receive a partially updated or inconsistent description.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-rich-59b1aca6 (bugfix)

When text containing a mix of single and double width characters is wrapped to fit a specified width, some characters are missing from the output. The application should correctly wrap the text, respecting the cell width of each character, so that all characters are present in the output and the lines do not exceed the specified width.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-scrapy-23abf7e1 (bugfix)

When a user views a webpage generated by the application, relative links sometimes resolve incorrectly. This happens when the webpage already defines a base URL, or when the structure of the webpage is non-standard (e.g., missing or misplaced head elements). The user expects all links on the page to resolve correctly, respecting any base URL already defined in the webpage, or having a correct base URL automatically added if one is missing. Incorrect link resolution causes navigation to fail or lead to unexpected content.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-sqlglot-0a27bf8a (bugfix)

When creating a view with a definer, the parser sometimes fails to correctly interpret the definer if it's not a simple identifier. Specifically, strings enclosed in quotes or the keyword 'default' are not parsed as the definer. I expect the parser to accept these as valid definer values, similar to how it handles a simple identifier. Currently, it only works when the definer is a single, unquoted identifier.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-sqlglot-70a5027e (bugfix)

When a user runs a query that asks for a total or average value, but only for rows that meet a certain condition, the system produces an error or incorrect output in Doris. Users expect the system to either correctly process these queries in Doris or clearly indicate that this type of query is not supported. Currently, these queries are not handled as expected, causing issues for users trying to perform conditional aggregations.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bf-sqlglot-b1528534 (bugfix)

When I ask the system to expand an array into rows and also get the index of each row, the resulting query for one particular database includes an extra, unnecessary layer of nesting. This extra nesting causes problems when I try to combine this result with other data. I expect the query to directly produce the expanded rows and their indices without this extra layer.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-werkzeug-eef696b1 (bugfix)

When a user sends data intended as JSON in a request, but doesn't indicate this with the correct information in the request headers, they currently receive a general error message saying something went wrong with the request. Instead, the user should receive a more specific error message explaining that the format of the data sent is not supported. They expect a clear indication that the data needs to be sent in a different format.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## p3-hidden-10-na (rename_hidden)

There is a data container class used for event data. It's currently named in a way that conflicts with other things in the project. I need to rename this data container class to something else, specifically to 'Conduit'. This change needs to be applied everywhere in the project where this container is used – in function calls, variable assignments, and within tests. It's important that all references are updated to the new name, and no old references remain. The tests should continue to pass after this change.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- flag: little to describe: no docstring and at most 3 body lines
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
