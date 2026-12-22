# No-anchor prompts: review sample

25 of 139 accepted prompts (157 generated, 18 rejected by the scrubber), drawn with seed 907.

## bd-move-05-na (move)

A function that calculates a blended RGB color is currently defined in the color handling module. I need to move this function to a newly created module for relocated operations. After the move, update all uses of this function throughout the project – including tests, type stubs, and string-based code – to import it from the new module. The original module should no longer define or re-export this function, but may import it from the new module if it still needs to use it.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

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

## bf-fastmcp-022dcfeb (bugfix)

When the application tries to show available skills, sometimes it fails to connect to the source of the skill information. If the source is an older version, nothing appears in the list. If the source provides skill information in an unexpected format, the application stops working. I need the application to avoid trying to get skills from older sources, and to show as many valid skills as possible, skipping any that are badly formatted, and logging a message when it does so. If the entire response from the source is unreadable, the application should report a general error.

- attempts: 2

## bf-fastmcp-9e5fefdb (bugfix)

The system currently rejects resource URIs that contain percent-encoded forward slashes or backslashes in the path segments. A user providing a valid skill with a resource URI containing a percent-encoded forward slash will receive a validation error. The system should accept these URIs, decode the percent-encoded characters, and validate the resulting path segments as before. The user expects to be able to define skills with resource URIs that include percent-encoded characters, and that the system correctly handles them after decoding.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-fastmcp-ddf9f06b (bugfix)

The application unexpectedly stops during shutdown when a user interrupts it with something like Ctrl+C. Specifically, the interruption causes an error that prevents necessary cleanup tasks, such as closing database connections or saving buffered data, from completing. The user expects the application to shut down gracefully even when interrupted, ensuring all resources are properly released and data is saved.

- attempts: 1

## bf-fastmcp-e4be5488 (bugfix)

The user is using a feature where the system scans a directory for code and makes it available. When this scanning happens repeatedly (with a setting enabled to do so), the system is not correctly handling changes to the code. Specifically, if a file is modified, the system doesn't always pick up the new version, and old versions of components can linger. Also, modules that were loaded by the application before the scanning started are being re-imported during the scan, which is not the intended behavior. The user expects that when the scanning happens repeatedly, the system will always use the latest version of the code and that existing application imports will remain unchanged.

- flag: multi-site fix: 9 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-instructor-9eebba28 (bugfix)

The application makes multiple requests to a remote service, sometimes encountering errors like rate limits or server errors. Currently, the system reports the total number of requests made as a product of the configured retry limits for both the underlying SDK and the Instructor validation process. This is inaccurate. The user expects to see the actual number of HTTP requests made, which is affected by successful responses and SDK retries, not just the maximum possible number of requests based on the retry configuration. The documentation should clarify this distinction and explain how to interpret the different attempt counts.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-instructor-e9d5b84c (bugfix)

When I turn on detailed logging, I see sensitive information like API keys and authorization tokens appearing in the logs. I expect the logs to only include information about how the request is being prepared and the expected response format, without revealing any credentials or authentication details. This occurs when I'm trying to debug requests and responses.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-marshmallow-070dde08 (bugfix)

Currently, when a user provides a schema with a field that always has the same value, marked as required, and attempts to load an empty input, an error is raised. The user expects that if a field is defined to always return a specific value, it should do so even if the input is empty or contains a different value, and that marking it as required should not prevent this behavior. The system should allow a field with a fixed value to be marked as required without causing an error during loading with an empty input.

- attempts: 2

## bf-marshmallow-2b84b56e (bugfix)

Currently, when a user provides an empty or missing value to a field that uses a function to determine its value, and that field also has a length validator, the validation fails. The user expects that if the function returns a special missing value, the length validator will not trigger an error, allowing the deserialization to proceed without issues. This is especially relevant when dealing with optional data where the absence of a value should be handled gracefully.

- attempts: 1

## bf-marshmallow-5761beab (bugfix)

When I define a nested structure where I'm extracting a specific part of a contained object, and that part is identified by an empty identifier, the process of converting a dictionary into a more complex object fails. I expect the system to still be able to find the correct information within the contained object using the name of the part if no identifier is provided. Currently, it seems to ignore that part of the contained object altogether during the conversion.

- attempts: 2

## bf-marshmallow-902f99c4 (bugfix)

When a user enters a web address that only includes a domain name followed by a fragment identifier – like an address pointing to a specific section within a page – the system incorrectly flags it as invalid. The user expects that addresses with these section identifiers are acceptable, even if they don’t specify a particular page or file path.

- attempts: 2

## bf-marshmallow-b4bdecd4 (bugfix)

Currently, when a user provides a boolean value to a field that expects a time duration, the system throws a generic error message saying the input is not a valid period of time. Similarly, very large numbers are also flagged with the same generic error. I need the system to provide more specific error messages: a message indicating the input is invalid when a boolean is provided, and a message indicating the number is too large when a very large number is provided. The user should understand the specific reason for the error.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-packaging-491af5d5 (bugfix)

When a user combines multiple environment constraints with 'and' or 'or', the resulting string representation becomes deeply nested with parentheses. For example, a long chain of constraints results in a string with many levels of parentheses. Users expect that combining multiple constraints with the same operator should produce a flat string without unnecessary nesting. This is especially important for long chains as it impacts readability and potentially performance when serializing or comparing the combined constraints.

- flag: multi-site fix: 4 functions
- attempts: 2

## bf-packaging-4d7875f8 (bugfix)

Currently, when a user provides a marker expression with a very large number of nested parentheses, the system crashes with a recursion error. The user expects the system to handle deeply nested marker expressions gracefully. Specifically, the system should report an error indicating that the marker expression is nested too deeply, rather than crashing. The maximum allowed nesting level is 200 parentheses.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-packaging-8c37b047 (bugfix)

Currently, when processing a string that represents a license expression, the system fails to handle references containing non-ASCII characters. A user providing a license expression with a reference that includes characters outside the ASCII range will encounter an error. I need the system to reject license references that contain non-ASCII characters, and to provide a clear error message when it does so. The user expects that only valid SPDX license references are accepted.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-packaging-f1c57155 (bugfix)

When loading a serialized object representing a direct URL that was created with an older version of this library (specifically versions 26.0 or 26.1), the loading process fails. I expect to be able to load these older serialized objects without errors, as the code is designed to maintain backwards compatibility. The error seems to be related to how the internal state of the object is handled during the loading process. It appears the older serialization format stores the object's internal dictionary, but the current loading code doesn't correctly process this format. I've verified this with example serialized data created using both packaging versions 26.0 and 26.1.

- attempts: 2

## bf-pendulum-754ed58a (bugfix)

Currently, when a duration is copied, the copy doesn't always represent the same time span as the original, especially when weeks are involved. For example, a duration of nine days is represented as one week and two days after copying. I expect that a copied duration should be an exact replica of the original, preserving all components like weeks, months, and days without any unexpected conversions or rounding.

- attempts: 1

## bf-rich-f7aa3fb7 (bugfix)

When rendering text that includes ANSI escape codes for styling, the application sometimes fails to correctly interpret sequences where a style code is immediately followed by another code or no text. For example, a string like "\033[1mBOLD\033[m not bold" renders incorrectly, omitting the styled portion. I expect the styled text to be displayed correctly, with the bold style applied to 'BOLD' and then removed before ' not bold'.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-scrapy-0778a741 (bugfix)

Currently, when a redirect target URL contains only a fragment identifier or a URL-encoded version of a hash symbol, the system incorrectly appends the original request's fragment to the redirected URL. This results in a final URL that includes both fragments, which is not the intended behavior. I need the system to preserve the fragment in the redirect target if it exists, or to correctly handle encoded hash symbols, without adding the original fragment.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-scrapy-63d5ce62 (bugfix)

Currently, when a cookie is set with a domain that doesn't include a dot, and the requested host also doesn't include a dot, the cookie isn't correctly associated with the request. A user expects that if they set a cookie for a domain like 'example-host' and request 'example-host', the cookie should be included in the request headers. It also fails to correctly associate a cookie with a request when the domain is '127.0.0.1'.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-sqlglot-0a27bf8a (bugfix)

When creating a view with a definer, the parser sometimes fails to correctly interpret the definer if it's not a simple identifier. Specifically, strings enclosed in quotes or the keyword 'default' are not parsed as the definer. I expect the parser to accept these as valid definer values, similar to how it handles a simple identifier. Currently, it only works when the definer is a single, unquoted identifier.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## p3-hidden-11-na (rename_hidden)

There is a class that defines a table of routes for a web application. This class is used throughout the project to register routes using methods like adding routes for different request types. The name of this class needs to be changed to 'Conduit'. Please update all instances where the old name is used – in function calls, variable assignments, and within tests – to reflect the new name. This change should be comprehensive, covering all code, including template files, stub files, and strings. Ensure all tests continue to pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
