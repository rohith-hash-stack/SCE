# No-anchor prompts: review sample

25 of 56 accepted prompts (80 generated, 24 rejected by the scrubber), drawn with seed 907.

## bd-delete-04 (delete)

There is a function that checks if a given value is one of a predefined set of allowed values. If the value is not in the allowed set, it raises an error. This function is no longer needed. Please remove it from the codebase, ensuring that all existing tests continue to pass after the removal. I'm unsure if other parts of the code rely on this function's specific behaviour, so please be careful.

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

## bf-cattrs-304e3700 (bugfix)

When converting a dictionary to a named tuple using the conversion library, a user can enable detailed validation to get more specific error messages. Currently, if the user enables detailed validation when creating the structure hook for named tuples, it is silently ignored. The user expects that when detailed validation is enabled, any errors during the conversion process will be wrapped in a specific validation error, providing more context about what went wrong.

- attempts: 1

## bf-fastmcp-9e5fefdb (bugfix)

The system currently rejects resource URIs that contain percent-encoded forward slashes or backslashes in the path segments. A user providing a valid skill with a resource URI containing a percent-encoded forward slash will receive a validation error. The system should accept these URIs, decode the percent-encoded characters, and validate the resulting path segments as before. The user expects to be able to define skills with resource URIs that include percent-encoded characters, and that the system correctly handles them after decoding.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-fastmcp-ae6f1e5d (bugfix)

Currently, when a background task encounters an error, it's immediately reported to the client as a completed error result, regardless of whether the task has retry logic configured. I need the system to behave differently: if a task declares a retry policy, the task should be retried up to the configured number of attempts before reporting an error to the client. After exhausting all retry attempts, the error should then be reported to the client, masking details according to the server's error policy. If a custom retry handler declines to retry, the error should be reported to the client immediately.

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

## bf-instructor-ee3fa1cf (bugfix)

When initializing a client for a language model provider, the requested mode is not being passed through to the underlying client. For example, when a specific mode is selected, it isn't included in the arguments used to create the client. This means the client isn't configured to use the desired output format. I need the code to ensure that the selected mode is correctly passed to the underlying client initialization, so the client uses the requested mode.

- flag: multi-site fix: 7 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-instructor-faa7fbb1 (bugfix)

When processing a stream of responses from the Anthropic provider, if the stream ends with a message indicating it stopped due to reaching the maximum number of tokens, the user currently receives a silently truncated list of results. Instead, the user should receive an error indicating that the output was incomplete. This should only happen when the stream is expected to be a complete list of items, not just a single result.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-marshmallow-b4bdecd4 (bugfix)

Currently, when a user provides a boolean value to a field that expects a time duration, the system throws a generic error message saying the input is not a valid period of time. Similarly, very large numbers are also flagged with the same generic error. I need the system to provide more specific error messages: a message indicating the input is invalid when a boolean is provided, and a message indicating the number is too large when a very large number is provided. The user should understand the specific reason for the error.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-packaging-5a7d3386 (bugfix)

Currently, when a requirement string contains a version specifier that includes an equals sign, the parser incorrectly includes extra characters in the resulting specifier. For example, a requirement like 'foo===bar===' results in the specifier '===bar===' instead of just '===bar==='. The user expects the parser to correctly extract the version specifier, stopping at the first delimiter like a comma or semicolon, or at the end of the string if no delimiter is present. It should also strip any surrounding whitespace or parentheses.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-packaging-cf2cdf09 (bugfix)

The system generates tags describing the Python interpreter. Currently, if the interpreter's ABI includes 't', indicating a threaded build, the generated tags do not always include 'abi3t' when they should. A user expects that when a threaded CPython interpreter is detected, tags with 'abi3t' are included in the generated list, alongside other relevant tags. The system needs to correctly identify threaded builds and generate the appropriate tags.

- scrubber warning: code-like token `abi3t` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-sqlglot-ab03a263 (bugfix)

The system currently cannot select nested JSON objects using the dot-caret notation. When a user tries to query a nested JSON structure like a field within a field in a database type that doesn't support it, they receive an error. I'd like the system to allow this notation in one specific database system, but to still disallow it in others, raising an error in those cases.

- attempts: 2

## bf-sqlglot-eef45a56 (bugfix)

The system currently produces an empty array when aggregating a column that contains only null values. Users expect to receive a null value instead of an empty array in this scenario. This happens when using the aggregation function that collects values into an array. The system should return null when attempting to create an array from only nulls.

- attempts: 1

## bf-sqlglot-f0c46bb2 (bugfix)

When a user provides a query with a specific type of join that unpacks an array, the system fails to correctly interpret table aliases used within that join. This results in parsing errors and prevents the creation of certain types of views that rely on this join type. The user expects queries with these array-unpacking joins and table aliases to be parsed without errors, and to be able to define views using them.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## p3-hidden-08 (rename_hidden)

The application currently has a function that takes a raw language model response and transforms it into a structured format. This function is used throughout the codebase and in tests. I need this function to be renamed to reflect a change in its role. Please rename all instances of this function, including calls, references, and test cases, ensuring that the application continues to function correctly after the change. The renaming should be comprehensive, covering all occurrences within the project, including templates, stub files, and code within strings. The old function name should not be retained as an alias.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## p3-hidden-11-na (rename_hidden)

There is a class that defines a table of routes for a web application. This class is used throughout the project to register routes using methods like adding routes for different request types. The name of this class needs to be changed to 'Conduit'. Please update all instances where the old name is used – in function calls, variable assignments, and within tests – to reflect the new name. This change should be comprehensive, covering all code, including template files, stub files, and strings. Ensure all tests continue to pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## p3-hidden-12-na (rename_hidden)

There is an error class used to signal problems with the response payload from a server. This class is currently named in a way that doesn't clearly reflect its purpose within the system. I need to rename this error class to something more descriptive, specifically to 'Conduit'. Please update all instances where this error class is used – in function calls, variable assignments, and within tests – to reflect the new name. Ensure that the tests continue to pass after this change. It's important to only rename this specific error class and not others with similar names.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1
