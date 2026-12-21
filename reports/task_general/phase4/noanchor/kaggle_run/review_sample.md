# No-anchor prompts: review sample

25 of 70 accepted prompts (100 generated, 30 rejected by the scrubber), drawn with seed 907.

## bd-delete-05 (delete)

There is a function that attempts to convert a version string into a structured version object. If the input is already a structured version, it's returned as is. If the input is a string, it tries to parse it; if parsing fails, it returns nothing. Remove this function, ensuring that all existing tests continue to pass after the removal. It seems like other parts of the code might be calling this function to ensure version compatibility.

- flag: homonyms: `_coerce_version` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-delete-06 (delete)

The web server framework currently extracts path information from the WSGI environment and returns it as a string. This extraction is done by a dedicated function. I'd like to remove this function. The framework should still be able to handle requests correctly after this removal, and all existing tests should continue to pass without modification. It seems like this functionality might be handled elsewhere, or is no longer needed.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-move-01-na (move)

There is a function that raises an exception when an unsupported type is encountered during data structure conversion. This function is currently defined in a file alongside other utility functions. I need to move this function into a new, dedicated file. After moving it, update all places where this function is used – including in tests, type stubs, and any string literals containing code – to import it from the new file. The original file should no longer define or re-export this function, but may import it if it still needs to call it.

- attempts: 1

## bd-move-05-na (move)

A function that calculates a blended RGB color is currently defined in the color handling module. I need to move this function to a newly created module for relocated operations. After the move, update all uses of this function throughout the project – including tests, type stubs, and string-based code – to import it from the new module. The original module should no longer define or re-export this function, but may import it from the new module if it still needs to use it.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bd-move-06-na (move)

There is a utility function that accepts a variable number of boolean or potentially missing values and returns the first present boolean, or the last value if all inputs are missing. This function is currently defined in a file alongside other related utilities. I need to move this specific function into a new, dedicated file. After moving it, I need to update all places where this function is used – including in tests, other modules, and any string-based code – to import it from the new file. The original file should no longer define or expose this function, but may import it from the new location if needed.

- attempts: 2

## bd-signature-01 (signature)

The code currently accepts a data item as a positional argument when adding a new part to a multipart message. Change this so that the data item must be passed using its name. Update all places where this data item is passed to reflect this change, ensuring that existing tests continue to pass after the modification. This will enforce a more explicit way of providing the data item.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-signature-03 (signature)

A function that converts a datetime-like object to a different timezone currently accepts the target timezone as either a positional or keyword argument. Modify this so the timezone argument must always be specified using a keyword. Update all call sites of this function to use the keyword argument, and verify that all tests still pass. The timezone argument remains mandatory.

- flag: signature: the parameter name stays in the request
- attempts: 2

## bd-signature-08 (signature)

The code currently accepts a string message when finalizing an error collection. This message is used when raising an exception group. I need to modify the code so that this message must be passed by name, using the syntax message=... in every call. The message is a required parameter, so it must still be provided. Update all places where this message is passed to reflect this change, including any tests, ensuring all tests continue to pass after the modification.

- flag: signature: the parameter name stays in the request
- attempts: 2

## bf-aiohttp-dea24897 (bugfix)

The application sometimes fails with a cancellation error when writing data to a connection after a timeout or interruption. A user might be in the middle of an operation, like submitting a form or uploading a file, and the application unexpectedly fails. The application should handle these cancellations gracefully, ensuring that subsequent write operations on the same connection do not also fail. It should continue to function normally after recovering from the cancellation.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-arrow-403c29fd (bugfix)

The application sometimes returns an incorrect time when shifting dates and times, specifically around daylight saving time transitions. For example, shifting a time forward by one hour near the spring forward transition results in the wrong hour being calculated. I expect the time to be correctly adjusted, accounting for daylight saving time. The application should handle these transitions properly and return the expected time.

- flag: multi-site fix: 4 functions
- attempts: 1

## bf-cattrs-2ec13dd4 (bugfix)

When I provide a nested data structure with string-based type hints, the system fails to correctly convert it into a structured object and back. I expect the system to accurately roundtrip the data, preserving the nested structure and values. Currently, the conversion process seems to be failing when encountering these stringified type hints, resulting in data loss or incorrect object creation.

- attempts: 1

## bf-cattrs-304e3700 (bugfix)

When converting a dictionary to a named tuple using the conversion library, a user can enable detailed validation to get more specific error messages. Currently, if the user enables detailed validation when creating the structure hook for named tuples, it is silently ignored. The user expects that when detailed validation is enabled, any errors during the conversion process will be wrapped in a specific validation error, providing more context about what went wrong.

- attempts: 1

## bf-fastmcp-9e5fefdb (bugfix)

The system currently rejects resource URIs that contain percent-encoded forward slashes or backslashes in the path segments. A user providing a valid skill with a resource URI containing a percent-encoded forward slash will receive a validation error. The system should accept these URIs, decode the percent-encoded characters, and validate the resulting path segments as before. The user expects to be able to define skills with resource URIs that include percent-encoded characters, and that the system correctly handles them after decoding.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-fastmcp-e4be5488 (bugfix)

The user is using a feature where the system scans a directory for code and makes it available. When this scanning happens repeatedly (with a setting enabled to do so), the system is not correctly handling changes to the code. Specifically, if a file is modified, the system doesn't always pick up the new version, and old versions of components can linger. Also, modules that were loaded by the application before the scanning started are being re-imported during the scan, which is not the intended behavior. The user expects that when the scanning happens repeatedly, the system will always use the latest version of the code and that existing application imports will remain unchanged.

- flag: multi-site fix: 9 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-instructor-3d6ff42b (bugfix)

The system attempts to load data from a cache. Sometimes the cached data is in an older format where the entire cached value is treated as the model, and sometimes it's a dictionary with 'model' and 'raw' keys. Currently, if the cached data is a dictionary and contains a key named 'model' with a string value, the system always tries to interpret that string as a JSON document representing the model, even if that string is invalid or doesn't match the expected model structure. This causes issues when the cached data contains a legitimate object with a field also named 'model'. I need the system to first check if the 'model' value is a valid JSON string that can be parsed into the expected model. If parsing fails, or if the cached data isn't a dictionary with 'model' and 'raw' keys, it should fall back to treating the entire cached value as the model.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-instructor-65fea6ec (bugfix)

I am using a tool that processes responses from large language models. Previously, detailed raw responses from the provider were logged at the debug level. I've added functionality to control this logging with an environment variable. However, I'm observing that even when the environment variable is not set, or set to something other than '1', the raw responses are still being logged at the debug level. I expect that raw responses should only be logged when a specific environment variable is explicitly set to '1', and debug logging is enabled. The code includes a function that handles this logging, and it appears to be bypassing the environment variable check.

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

## bf-marshmallow-b4bdecd4 (bugfix)

Currently, when a user provides a boolean value to a field that expects a time duration, the system throws a generic error message saying the input is not a valid period of time. Similarly, very large numbers are also flagged with the same generic error. I need the system to provide more specific error messages: a message indicating the input is invalid when a boolean is provided, and a message indicating the number is too large when a very large number is provided. The user should understand the specific reason for the error.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-pendulum-62057549 (bugfix)

When I try to parse a string that looks like an interval, but only contains one date or duration and a forward slash, the parsing fails with an unexpected error. I expect the parsing to fail with a more specific error indicating the input is not a valid interval, rather than a generic parsing error. For example, if I input strings like '/2012' or '2012/', I currently get a general parsing error, but I would like a more descriptive error message.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-sqlglot-ab03a263 (bugfix)

The system currently cannot select nested JSON objects using the dot-caret notation. When a user tries to query a nested JSON structure like a field within a field in a database type that doesn't support it, they receive an error. I'd like the system to allow this notation in one specific database system, but to still disallow it in others, raising an error in those cases.

- attempts: 2

## bf-sqlglot-f0c46bb2 (bugfix)

When a user provides a query with a specific type of join that unpacks an array, the system fails to correctly interpret table aliases used within that join. This results in parsing errors and prevents the creation of certain types of views that rely on this join type. The user expects queries with these array-unpacking joins and table aliases to be parsed without errors, and to be able to define views using them.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-sqlglot-fb46cd78 (bugfix)

The system currently struggles to correctly translate date part extractions, like year, month, and day, from a query into equivalent SQLite. When a user requests these parts, the system produces incorrect SQL that doesn't return the expected integer or floating-point values. I need the system to accurately generate SQLite code for extracting date parts, ensuring the results match those from other database systems, and that the data types are handled correctly, especially when dividing to calculate things like the quarter.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## p3-hidden-08 (rename_hidden)

The application currently has a function that takes a raw language model response and transforms it into a structured format. This function is used throughout the codebase and in tests. I need this function to be renamed to reflect a change in its role. Please rename all instances of this function, including calls, references, and test cases, ensuring that the application continues to function correctly after the change. The renaming should be comprehensive, covering all occurrences within the project, including templates, stub files, and code within strings. The old function name should not be retained as an alias.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## p3-hidden-12-na (rename_hidden)

There is an error class used to signal problems with the response payload from a server. This class is currently named in a way that doesn't clearly reflect its purpose within the system. I need to rename this error class to something more descriptive, specifically to 'Conduit'. Please update all instances where this error class is used – in function calls, variable assignments, and within tests – to reflect the new name. Ensure that the tests continue to pass after this change. It's important to only rename this specific error class and not others with similar names.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1
