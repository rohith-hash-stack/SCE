# No-anchor prompts: review sample

25 of 152 accepted prompts (157 generated, 5 rejected by the scrubber), drawn with seed 907.

## bd-move-05-na (move)

A function that calculates a blended RGB color is currently defined in the color handling module. I need to move this function to a newly created module for relocated operations. After the move, update all uses of this function throughout the project – including tests, type stubs, and string-based code – to import it from the new module. The original module should no longer define or re-export this function, but may import it from the new module if it still needs to use it.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bd-move-08-na (move)

When defining a new database table, a specific operation prevents the creation of columns that enforce data distinctness. This operation is currently located with other database schema modification tools. I need to move this operation to a new file intended for operations that have been reorganized. After moving it, update all places where this operation is used – including within tests, other modules, and string literals – to import it from the new file. The original file should no longer contain or re-export this operation, but may import it if it still needs to use it. All tests must continue to pass after this change.

- attempts: 2

## bd-signature-03 (signature)

A function that converts a datetime-like object to a different timezone currently accepts the target timezone as either a positional or keyword argument. Modify this so the timezone argument must always be specified using a keyword. Update all call sites of this function to use the keyword argument, and verify that all tests still pass. The timezone argument remains mandatory.

- flag: signature: the parameter name stays in the request
- attempts: 2

## bd-signature-08 (signature)

The code currently accepts a string message when finalizing an error collection. This message is used when raising an exception group. I need to modify the code so that this message must be passed by name, using the syntax message=... in every call. The message is a required parameter, so it must still be provided. Update all places where this message is passed to reflect this change, including any tests, ensuring all tests continue to pass after the modification.

- flag: signature: the parameter name stays in the request
- attempts: 2

## bf-cattrs-573915b6 (bugfix)

Users who configure a custom factory to modify how data is converted, and who also enable a feature to include subclasses during conversion, sometimes encounter an error when processing data with deeply nested class relationships. They expect the conversion to complete successfully, correctly building objects even when inheritance is complex.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-fastmcp-022dcfeb (bugfix)

When the application tries to show available skills, sometimes it fails to connect to the source of the skill information. If the source is an older version, nothing appears in the list. If the source provides skill information in an unexpected format, the application stops working. I need the application to avoid trying to get skills from older sources, and to show as many valid skills as possible, skipping any that are badly formatted, and logging a message when it does so. If the entire response from the source is unreadable, the application should report a general error.

- attempts: 2

## bf-fastmcp-9e5fefdb (bugfix)

The system currently rejects resource URIs that contain percent-encoded forward slashes or backslashes in the path segments. A user providing a valid skill with a resource URI containing a percent-encoded forward slash will receive a validation error. The system should accept these URIs, decode the percent-encoded characters, and validate the resulting path segments as before. The user expects to be able to define skills with resource URIs that include percent-encoded characters, and that the system correctly handles them after decoding.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-fastmcp-c53e9a85 (bugfix)

Applications registered using a client-controlled document are sometimes granted broader permissions than the server administrator intends. Currently, requested scopes in the document are passed directly to the authorization server, even if those scopes are not permitted by the server’s configuration. The user expects that the server will enforce a list of allowed scopes, and only grant permissions within that list. The component responsible for handling these documents should check requested scopes against a server-defined allowlist, and only forward the overlapping scopes. If no requested scopes are allowed, the authorization process should fail. A new configuration option has been added to control the allowed scopes, and a function added to enforce this restriction.

- flag: multi-site fix: 6 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-litestar-90f5e710 (bugfix)

A user’s session data can be lost when connecting through newer network protocols. When a user sends multiple headers containing small pieces of information about their login status, the application only appears to read the first one, and ignores the rest. Similarly, the testing tools are combining multiple instances of the same header into a single, invalid header. A user expects all pieces of information sent in multiple headers to be correctly received, and for their session to be maintained across connections using modern network standards. The testing tools should accurately reflect the headers sent, without modification.

- flag: multi-site fix: 4 functions
- attempts: 2

## bf-litestar-a3af31ed (bugfix)

When serving static files, if a user requests a file through a symbolic link and the configuration disallows following symlinks outside the configured base directory, the server incorrectly returns a 200 status code for some requests. The user expects a 404 status code when the requested file is accessed through a symlink that points outside the allowed directory. This happens because the path resolution was only applied to the directory part of the path, not the file itself.

- attempts: 1

## bf-litestar-b8c14912 (bugfix)

The user sees that when a request body is defined only within a dependency provider, the data is not correctly decoded using the defined DTO. Instead, the raw data is received. The user expects the DTO to always be used for decoding the request body, regardless of where the body is declared.

- flag: multi-site fix: 8 functions
- attempts: 1

## bf-marshmallow-2b84b56e (bugfix)

Currently, when a user provides an empty or missing value to a field that uses a function to determine its value, and that field also has a length validator, the validation fails. The user expects that if the function returns a special missing value, the length validator will not trigger an error, allowing the deserialization to proceed without issues. This is especially relevant when dealing with optional data where the absence of a value should be handled gracefully.

- attempts: 1

## bf-marshmallow-5761beab (bugfix)

When I define a nested structure where I'm extracting a specific part of a contained object, and that part is identified by an empty identifier, the process of converting a dictionary into a more complex object fails. I expect the system to still be able to find the correct information within the contained object using the name of the part if no identifier is provided. Currently, it seems to ignore that part of the contained object altogether during the conversion.

- attempts: 2

## bf-packaging-491af5d5 (bugfix)

When a user combines multiple environment constraints with 'and' or 'or', the resulting string representation becomes deeply nested with parentheses. For example, a long chain of constraints results in a string with many levels of parentheses. Users expect that combining multiple constraints with the same operator should produce a flat string without unnecessary nesting. This is especially important for long chains as it impacts readability and potentially performance when serializing or comparing the combined constraints.

- flag: multi-site fix: 4 functions
- attempts: 2

## bf-packaging-4d7875f8 (bugfix)

Currently, when a user provides a marker expression with a very large number of nested parentheses, the system crashes with a recursion error. The user expects the system to handle deeply nested marker expressions gracefully. Specifically, the system should report an error indicating that the marker expression is nested too deeply, rather than crashing. The maximum allowed nesting level is 200 parentheses.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-packaging-9afc1879 (bugfix)

Currently, when creating a set of requirements from a list of strings, the system only accepts existing requirement objects. I need the system to also accept a list of strings representing requirements, and parse those strings into requirement objects automatically. If the string is not a valid requirement, an error should be raised. Additionally, the system should raise an error if the list contains elements that are not strings or requirement objects.

- attempts: 1

## bf-packaging-f1c57155 (bugfix)

When loading a serialized object representing a direct URL that was created with an older version of this library (specifically versions 26.0 or 26.1), the loading process fails. I expect to be able to load these older serialized objects without errors, as the code is designed to maintain backwards compatibility. The error seems to be related to how the internal state of the object is handled during the loading process. It appears the older serialization format stores the object's internal dictionary, but the current loading code doesn't correctly process this format. I've verified this with example serialized data created using both packaging versions 26.0 and 26.1.

- attempts: 2

## bf-pendulum-24ff0e58 (bugfix)

A user trying to determine a date within a period – like a month, quarter, or year – that corresponds to a particular day of the week is getting results that vary depending on their system’s calendar configuration. For example, a date calculated as being on a certain weekday in one month might be different when viewed in another month, even if the settings within the application haven't changed. The user expects to consistently get the correct date for a given weekday within a period, independent of their system’s calendar settings, with the week always starting on a Monday.

- flag: multi-site fix: 4 functions
- attempts: 2

## bf-pendulum-599b44b1 (bugfix)

When working with dates and times in a timezone that has daylight saving transitions, calculating the start or end of a unit like 'minute', 'hour', 'day', 'month', or 'year' sometimes returns the wrong offset from UTC. Specifically, before a transition, the offset is correct, but after the transition, the offset is incorrect. I need the calculations to consistently return the correct offset, taking into account whether the transition has occurred for the given date.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-pendulum-754ed58a (bugfix)

Currently, when a duration is copied, the copy doesn't always represent the same time span as the original, especially when weeks are involved. For example, a duration of nine days is represented as one week and two days after copying. I expect that a copied duration should be an exact replica of the original, preserving all components like weeks, months, and days without any unexpected conversions or rounding.

- attempts: 1

## bf-rich-5a999f49 (bugfix)

When rendering text to the terminal, if a user sets a height for the rendering area that, when combined with padding, results in a negative height, the application crashes. The user expects the application to handle this gracefully, either by clamping the height to zero or by adjusting the padding to prevent the negative height, and continue rendering without crashing.

- attempts: 1

## bf-scrapy-0778a741 (bugfix)

Currently, when a redirect target URL contains only a fragment identifier or a URL-encoded version of a hash symbol, the system incorrectly appends the original request's fragment to the redirected URL. This results in a final URL that includes both fragments, which is not the intended behavior. I need the system to preserve the fragment in the redirect target if it exists, or to correctly handle encoded hash symbols, without adding the original fragment.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-scrapy-23abf7e1 (bugfix)

When a user views a webpage generated by the application, relative links sometimes resolve incorrectly. This happens when the webpage already defines a base URL, or when the structure of the webpage is non-standard (e.g., missing or misplaced head elements). The user expects all links on the page to resolve correctly, respecting any base URL already defined in the webpage, or having a correct base URL automatically added if one is missing. Incorrect link resolution causes navigation to fail or lead to unexpected content.

- attempts: 2

## bf-sqlglot-43a4a49b (bugfix)

When a user enters a query with the 'EVERY' function, the system incorrectly interprets it as a standard function and attempts to translate it into a dialect-specific equivalent. Instead, the system should recognize 'EVERY' as a logical operator and handle it accordingly, preserving its logical meaning across different database systems. This is especially noticeable when validating the query's structure, where the expected result type differs from what 'EVERY' represents.

- attempts: 1

## bf-sqlglot-eef45a56 (bugfix)

The system currently produces an empty array when aggregating a column that contains only null values. Users expect to receive a null value instead of an empty array in this scenario. This happens when using the aggregation function that collects values into an array. The system should return null when attempting to create an array from only nulls.

- attempts: 1
