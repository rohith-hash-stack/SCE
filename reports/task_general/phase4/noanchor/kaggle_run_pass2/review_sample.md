# No-anchor prompts: review sample

25 of 129 accepted prompts (157 generated, 28 rejected by the scrubber), drawn with seed 907.

## bd-delete-01 (delete)

There is a function that creates a string representation of a type, used internally for schema building. This function handles generic types and type aliases, and constructs a unique identifier based on the type's module, name, and memory address. Remove this function. Ensure all existing tests continue to pass after its removal, as other parts of the code likely rely on its functionality or the format it produces.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-delete-03 (delete)

Within a server context, there's a way to access details about the current interaction. Currently, if you try to use this context information when no interaction is actively happening, an error message appears to the user. I need to remove the ability to access this interaction detail entirely, but all server functionality and tests must continue to work as before. The tests might need to be updated to not expect this information to be available.

- attempts: 2

## bd-delete-08 (delete)

The application has a component that figures out how the Python script was initially launched, including the executable and any arguments. This information is then used to recreate the launch conditions for restarting the process. Remove this component. The application should still be able to restart correctly without it, and all existing tests must continue to pass after the removal. It handles cases where the script is run directly, or as a module.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bd-move-08-na (move)

When defining a new database table, a specific operation prevents the creation of columns that enforce data distinctness. This operation is currently located with other database schema modification tools. I need to move this operation to a new file intended for operations that have been reorganized. After moving it, update all places where this operation is used – including within tests, other modules, and string literals – to import it from the new file. The original file should no longer contain or re-export this operation, but may import it if it still needs to use it. All tests must continue to pass after this change.

- attempts: 2

## bd-signature-02 (signature)

There is a function that accepts a locale identifier as input. Currently, the identifier can be passed as the first argument. I need to modify this so that the identifier must be passed using its name. This change should be applied to every place where the function is called. The application should continue to function as before, and all existing tests must still pass. The identifier is still a required input.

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

## bf-aiohttp-a6306fc4 (bugfix)

When reading data from a stream, the application sometimes stops reading at the wrong place when a specific separator appears, split across multiple chunks of data. A user expects to read up to and including the complete separator, and then continue reading from the data after the separator. Instead, the application sometimes includes extra data after the separator in the current read, or fails to find the separator at all. This happens with multi-byte separators when the bytes are delivered in separate chunks.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-aiohttp-ced8133e (bugfix)

Currently, when a user sends a request with a multipart form data body part that has a declared content length of zero, the application crashes. The user expects that a zero-length body part should be handled gracefully, similar to other body parts with a known length, and that the request should not result in an application crash. The application should instead return an empty chunk for the zero-length part.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-aiohttp-dea24897 (bugfix)

The application sometimes fails with a cancellation error when writing data to a connection after a timeout or interruption. A user might be in the middle of an operation, like submitting a form or uploading a file, and the application unexpectedly fails. The application should handle these cancellations gracefully, ensuring that subsequent write operations on the same connection do not also fail. It should continue to function normally after recovering from the cancellation.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-cattrs-30fb43e1 (bugfix)

When I try to convert a class instance to a dictionary, and the class uses type hints that are strings instead of actual types, the conversion fails. I expect the conversion to work correctly, resolving the string type hints and producing a dictionary with the correct data. The application currently does not handle these stringified type hints properly, leading to incorrect or missing data in the resulting dictionary.

- attempts: 1

## bf-cattrs-f4a73850 (bugfix)

When converting to a typed dictionary, if the input is not a dictionary, the user sees a generic error message saying 'expected a mapping'. Instead, the user should see a more specific error message indicating the invalid type of the input, for example, 'expected a mapping, not int' or 'expected a mapping, not list'. This applies when the input is something other than a dictionary.

- attempts: 1

## bf-fastmcp-ae6f1e5d (bugfix)

Currently, when a background task encounters an error, it's immediately reported to the client as a completed error result, regardless of whether the task has retry logic configured. I need the system to behave differently: if a task declares a retry policy, the task should be retried up to the configured number of attempts before reporting an error to the client. After exhausting all retry attempts, the error should then be reported to the client, masking details according to the server's error policy. If a custom retry handler declines to retry, the error should be reported to the client immediately.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-fastmcp-ddf9f06b (bugfix)

The application unexpectedly stops during shutdown when a user interrupts it with something like Ctrl+C. Specifically, the interruption causes an error that prevents necessary cleanup tasks, such as closing database connections or saving buffered data, from completing. The user expects the application to shut down gracefully even when interrupted, ensuring all resources are properly released and data is saved.

- attempts: 1

## bf-instructor-24752a62 (bugfix)

The system attempts to create a unique key for caching requests based on the input arguments. Currently, if a dictionary is used as part of the input, and that dictionary contains keys that are not strings (like integers or booleans), the system fails to generate a cache key and bypasses the cache. This means that requests with the same data but different key types in the context will be treated as unique, even if the stringified versions of the keys would be equivalent. I would like the system to handle dictionaries with non-string keys gracefully, either by converting them to string keys or by rejecting them with a clear error message, so that the cache can be used effectively with a wider range of input data.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-marshmallow-2b84b56e (bugfix)

Currently, when a user provides an empty or missing value to a field that uses a function to determine its value, and that field also has a length validator, the validation fails. The user expects that if the function returns a special missing value, the length validator will not trigger an error, allowing the deserialization to proceed without issues. This is especially relevant when dealing with optional data where the absence of a value should be handled gracefully.

- attempts: 1

## bf-marshmallow-902f99c4 (bugfix)

When a user enters a web address that only includes a domain name followed by a fragment identifier – like an address pointing to a specific section within a page – the system incorrectly flags it as invalid. The user expects that addresses with these section identifiers are acceptable, even if they don’t specify a particular page or file path.

- attempts: 2

## bf-marshmallow-b4bdecd4 (bugfix)

Currently, when a user provides a boolean value to a field that expects a time duration, the system throws a generic error message saying the input is not a valid period of time. Similarly, very large numbers are also flagged with the same generic error. I need the system to provide more specific error messages: a message indicating the input is invalid when a boolean is provided, and a message indicating the number is too large when a very large number is provided. The user should understand the specific reason for the error.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-packaging-8c37b047 (bugfix)

Currently, when processing a string that represents a license expression, the system fails to handle references containing non-ASCII characters. A user providing a license expression with a reference that includes characters outside the ASCII range will encounter an error. I need the system to reject license references that contain non-ASCII characters, and to provide a clear error message when it does so. The user expects that only valid SPDX license references are accepted.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-pydantic-b0cd9d34 (bugfix)

When generating a JSON schema from a Pydantic model that includes standard library dataclasses or typed dictionaries, configuration settings from the parent model, like string length restrictions, were not always being applied to the schema for those nested types. A user would see that these nested types did not have the expected validation rules in their schema. I need the schema generation to propagate these configuration settings to the nested dataclasses and typed dictionaries unless those nested types define their own configuration.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-rich-f7aa3fb7 (bugfix)

When rendering text that includes ANSI escape codes for styling, the application sometimes fails to correctly interpret sequences where a style code is immediately followed by another code or no text. For example, a string like "\033[1mBOLD\033[m not bold" renders incorrectly, omitting the styled portion. I expect the styled text to be displayed correctly, with the bold style applied to 'BOLD' and then removed before ' not bold'.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-scrapy-63d5ce62 (bugfix)

Currently, when a cookie is set with a domain that doesn't include a dot, and the requested host also doesn't include a dot, the cookie isn't correctly associated with the request. A user expects that if they set a cookie for a domain like 'example-host' and request 'example-host', the cookie should be included in the request headers. It also fails to correctly associate a cookie with a request when the domain is '127.0.0.1'.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-sqlglot-c32d7e36 (bugfix)

Users are encountering an error when trying to use the term 'current_path' in their SQL queries. The system does not recognize it as a valid identifier or function. They expect to be able to select the current path as a column, and to use it in a query without syntax errors. The system should treat 'current_path' as a valid expression, similar to how it handles other built-in functions.

- scrubber warning: code-like token `current_path` (not a repository name)
- attempts: 1

## bf-werkzeug-eef696b1 (bugfix)

When a user sends data intended as JSON in a request, but doesn't indicate this with the correct information in the request headers, they currently receive a general error message saying something went wrong with the request. Instead, the user should receive a more specific error message explaining that the format of the data sent is not supported. They expect a clear indication that the data needs to be sent in a different format.

- attempts: 2

## p3-hidden-11-na (rename_hidden)

There is a class that defines a table of routes for a web application. This class is used throughout the project to register routes using methods like adding routes for different request types. The name of this class needs to be changed to 'Conduit'. Please update all instances where the old name is used – in function calls, variable assignments, and within tests – to reflect the new name. This change should be comprehensive, covering all code, including template files, stub files, and strings. Ensure all tests continue to pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
