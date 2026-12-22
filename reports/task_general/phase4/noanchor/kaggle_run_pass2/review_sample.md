# No-anchor prompts: review sample

25 of 121 accepted prompts (157 generated, 36 rejected by the scrubber), drawn with seed 907.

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

## bd-move-05-na (move)

A function that calculates a blended RGB color is currently defined in the color handling module. I need to move this function to a newly created module for relocated operations. After the move, update all uses of this function throughout the project – including tests, type stubs, and string-based code – to import it from the new module. The original module should no longer define or re-export this function, but may import it from the new module if it still needs to use it.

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

## bf-aiohttp-dea24897 (bugfix)

The application sometimes fails with a cancellation error when writing data to a connection after a timeout or interruption. A user might be in the middle of an operation, like submitting a form or uploading a file, and the application unexpectedly fails. The application should handle these cancellations gracefully, ensuring that subsequent write operations on the same connection do not also fail. It should continue to function normally after recovering from the cancellation.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-cattrs-2ec13dd4 (bugfix)

When I provide a nested data structure with string-based type hints, the system fails to correctly convert it into a structured object and back. I expect the system to accurately roundtrip the data, preserving the nested structure and values. Currently, the conversion process seems to be failing when encountering these stringified type hints, resulting in data loss or incorrect object creation.

- attempts: 1

## bf-cattrs-64cb825c (bugfix)

Currently, when I define custom structure or unstructure overrides for a class using a dictionary, the unstructure function doesn't seem to pick up the overrides that I've defined. I expect both the structure and unstructure functions to reflect the same overrides that I've set in the dictionary. For example, if I rename an attribute for structuring, I want that rename to also apply when unstructuring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-fastmcp-ae6f1e5d (bugfix)

Currently, when a background task encounters an error, it's immediately reported to the client as a completed error result, regardless of whether the task has retry logic configured. I need the system to behave differently: if a task declares a retry policy, the task should be retried up to the configured number of attempts before reporting an error to the client. After exhausting all retry attempts, the error should then be reported to the client, masking details according to the server's error policy. If a custom retry handler declines to retry, the error should be reported to the client immediately.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-fastmcp-c53e9a85 (bugfix)

Applications registered using a client-controlled document are sometimes granted broader permissions than the server administrator intends. Currently, requested scopes in the document are passed directly to the authorization server, even if those scopes are not permitted by the server’s configuration. The user expects that the server will enforce a list of allowed scopes, and only grant permissions within that list. The component responsible for handling these documents should check requested scopes against a server-defined allowlist, and only forward the overlapping scopes. If no requested scopes are allowed, the authorization process should fail. A new configuration option has been added to control the allowed scopes, and a function added to enforce this restriction.

- flag: multi-site fix: 6 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-fastmcp-ddf9f06b (bugfix)

The application unexpectedly stops during shutdown when a user interrupts it with something like Ctrl+C. Specifically, the interruption causes an error that prevents necessary cleanup tasks, such as closing database connections or saving buffered data, from completing. The user expects the application to shut down gracefully even when interrupted, ensuring all resources are properly released and data is saved.

- attempts: 1

## bf-instructor-87d36cc7 (bugfix)

When using the Bedrock integration in tools mode, a user can specify which tool to use. Previously, the system was ignoring the user’s tool choice and always forcing the use of a specific tool. Now, a user expects to be able to explicitly set the tool they want to use, and have that choice respected by the system. If the user does not specify a tool choice, the system should still default to the previously forced tool.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-litestar-c5133fbd (bugfix)

When a Pydantic model is used as a dependency, and that model has fields without default values, the application fails to start, reporting missing declarations for those fields. Users expect the application to start successfully, even if those fields are not provided at runtime, and to handle missing values as appropriate when the endpoint is called. The issue occurs because the dependency injection mechanism wasn't correctly identifying required fields in the Pydantic model.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-marshmallow-070dde08 (bugfix)

Currently, when a user provides a schema with a field that always has the same value, marked as required, and attempts to load an empty input, an error is raised. The user expects that if a field is defined to always return a specific value, it should do so even if the input is empty or contains a different value, and that marking it as required should not prevent this behavior. The system should allow a field with a fixed value to be marked as required without causing an error during loading with an empty input.

- attempts: 2

## bf-marshmallow-902f99c4 (bugfix)

When a user enters a web address that only includes a domain name followed by a fragment identifier – like an address pointing to a specific section within a page – the system incorrectly flags it as invalid. The user expects that addresses with these section identifiers are acceptable, even if they don’t specify a particular page or file path.

- attempts: 2

## bf-marshmallow-b4bdecd4 (bugfix)

Currently, when a user provides a boolean value to a field that expects a time duration, the system throws a generic error message saying the input is not a valid period of time. Similarly, very large numbers are also flagged with the same generic error. I need the system to provide more specific error messages: a message indicating the input is invalid when a boolean is provided, and a message indicating the number is too large when a very large number is provided. The user should understand the specific reason for the error.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-scrapy-54da6c88 (bugfix)

The documentation states that a response status code of 999 indicates throttling, and suggests adjusting the download speed or using download slots to resolve it. However, the documentation also describes an older way to control how many requests happen at once, which is now discouraged in favor of a different setting. When a spider uses the older setting, a warning message appears, but it's still used instead of the new setting. I've noticed that the documentation for download slots now refers to a specific configuration setting directly, rather than relying on a value defined within the spider itself. I'm seeing that a value defined within the spider to control download speed is no longer respected when using the configuration setting for download slots. I expect the documentation to accurately reflect the current behaviour, and that the spider's speed setting is not used when the configuration setting is active.

- flag: multi-site fix: 11 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-scrapy-63d5ce62 (bugfix)

Currently, when a cookie is set with a domain that doesn't include a dot, and the requested host also doesn't include a dot, the cookie isn't correctly associated with the request. A user expects that if they set a cookie for a domain like 'example-host' and request 'example-host', the cookie should be included in the request headers. It also fails to correctly associate a cookie with a request when the domain is '127.0.0.1'.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-sqlglot-ab03a263 (bugfix)

The system currently cannot select nested JSON objects using the dot-caret notation. When a user tries to query a nested JSON structure like a field within a field in a database type that doesn't support it, they receive an error. I'd like the system to allow this notation in one specific database system, but to still disallow it in others, raising an error in those cases.

- attempts: 2

## bf-sqlglot-b1896fd0 (bugfix)

When a query includes a feature to expand an array into rows and retrieve the position of each row (an offset), the generated SQL is sometimes incorrect. A user expects the position to start at zero, but the system produces a different value. This happens when expanding a single array and requesting the offset. This impacts queries that rely on the correct row position after the array is expanded.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-werkzeug-eef696b1 (bugfix)

When a user sends data intended as JSON in a request, but doesn't indicate this with the correct information in the request headers, they currently receive a general error message saying something went wrong with the request. Instead, the user should receive a more specific error message explaining that the format of the data sent is not supported. They expect a clear indication that the data needs to be sent in a different format.

- attempts: 2

## p3-hidden-11-na (rename_hidden)

There is a class that defines a table of routes for a web application. This class is used throughout the project to register routes using methods like adding routes for different request types. The name of this class needs to be changed to 'Conduit'. Please update all instances where the old name is used – in function calls, variable assignments, and within tests – to reflect the new name. This change should be comprehensive, covering all code, including template files, stub files, and strings. Ensure all tests continue to pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## p3-hidden-14 (rename_hidden)

There is a function that converts Python objects into XML strings. This function is used in several places throughout the project, including in code, tests, and potentially within string literals or template files. I need to rename this function to render_as_xml and update all instances where the original name was used to reflect the change. Ensure that all calls, references, and test cases are updated to use the new name. The goal is to completely replace the old name with the new one, without leaving any aliases behind.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
