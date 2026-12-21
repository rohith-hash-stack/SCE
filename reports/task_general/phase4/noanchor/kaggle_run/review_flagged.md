# No-anchor prompts: flagged and rejected

18 tasks: every rejection, every writer-ambiguous answer, and every mechanical flag (multi-site fix, signature, homonyms, little to describe, reveals the target).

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

## bf-litestar-686d14fc (bugfix) - REJECTED

The application allows defining parameters at the application level that apply to all routes. These parameters can have constraints, like minimum or maximum values. Recently, a feature was added to mark these parameters as 'documentation only'. When a parameter is marked as 'documentation only', its constraints should be included in the API documentation, but not enforced during request validation.

Currently, if a user defines an application-level parameter with constraints but *without* specifying a type (like string or integer), the application fails to start. The user expects to be able to define these parameters with constraints for documentation purposes only, even without a type annotation, as long as they are marked as 'documentation_only'. The application should allow this and include the constraints in the documentation without validating the parameter's value. Specifically, the process of determining the type information for a parameter should not require a type annotation if the parameter is marked as documentation only.

- scrubber warning: code-like token `documentation_only` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `_annotation_for` (every word of it)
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

## bf-sqlglot-c891883e (bugfix)

I am seeing issues with how the SQL parser handles dollar-quoted strings, also known as heredoc strings. Currently, the parser is too restrictive about what characters are allowed in the tag portion of the string. For example, a string like $1aSELECT x + 1$1a is not being parsed correctly, and is instead being split into multiple tokens. I expect the parser to correctly identify the entire string as a single heredoc string, even if the tag contains alphanumeric characters. The parser should also correctly handle cases where the tag starts with a digit.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
