# No-anchor prompts: review sample

25 of 69 accepted prompts (86 generated, 17 rejected by the scrubber), drawn with seed 907.

## v2-delete-03 (delete)

The system can find tools based on a user's text input. This functionality is currently built inside a function that sets up tools. I need to remove the ability to find tools using text, but the overall tool setup process must still work correctly, and any existing tests must continue to pass. Users should no longer be able to ask the system to locate tools by describing what they do.

- flag: homonyms: `search` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-delete-05 (delete)

There is a property that returns the object itself. It's intended for backwards compatibility with older versions of the software, and logs a warning when accessed. This property is no longer needed and should be removed. Ensure that all existing tests continue to pass after removing it.

- flag: homonyms: `settings` is defined more than once in the repository
- attempts: 1

## v2-delete-12 (delete)

A property provides access to a dictionary containing contextual information from a parent object that defines data structure. This property is no longer needed and should be removed. After removal, all existing tests must continue to pass without any changes. The property is part of a definition for a data type.

- attempts: 2

## v2-delete-14 (delete)

There is a function that attempts to evaluate a type annotation, falling back to an alternative evaluation method if the standard one fails. This alternative method is used to support newer typing constructs in older Python versions. Remove this function. The remaining tests in the project must continue to pass after its removal, meaning any functionality it provided must be handled elsewhere or is no longer needed.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-15 (delete)

There is a function that determines the return type of another function. It checks if an explicit return type is provided; if not, it attempts to retrieve it from the function's type annotation. I need to remove this function entirely, ensuring that all existing tests continue to pass after its removal. It appears to be used internally to help determine types.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-18 (delete)

There is a method on a response object that is intended to provide an iterator of events from a stream. However, this method always returns immediately without yielding any events, effectively doing nothing. Remove this method, as it is unused and misleading. Ensure that all existing tests continue to pass after removing it.

- flag: homonyms: `_get_event_iterator` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-20 (delete)

The system includes a feature that converts a series generation expression into SQL compatible with a specific data warehouse. This conversion involves handling the inclusivity or exclusivity of the series' end value. I need to remove this conversion feature completely, ensuring that all existing tests still pass after the removal. The code currently defines a function to perform this conversion.

- flag: homonyms: `generateseries_sql` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-delete-24 (delete)

The application currently provides information about the portion of a resource being sent in a response, even if that information isn't explicitly provided. A user expects to receive the full resource if no partial content information is given. Please remove the mechanism that calculates and provides this partial content information. All existing tests should continue to pass after this change.

- flag: homonyms: `content_range` is defined more than once in the repository
- attempts: 2

## v2-delete-25 (delete)

The application sometimes crashes with an error indicating that a required feature is not implemented when trying to access certain data. This happens when the application attempts to retrieve a mapping from an object. Remove the part of the code that causes this error. The application should then work as expected, and all tests should still pass. Users expect to be able to retrieve this data without a crash.

- flag: homonyms: `lookup` is defined more than once in the repository
- flag: little to describe: no docstring and at most 3 body lines
- attempts: 2

## v2-delete-27 (delete)

Currently, when a user sends a request with a very large amount of data, the server limits how much data it will process. This prevents the server from being overwhelmed. Remove this limitation. The server should now accept and attempt to process all data sent by the user, even if it's very large. Existing functionality should not be broken, and all tests must pass. The user expects to receive a response for any data they send, regardless of size.

- attempts: 2

## v2-move-01 (move)

There is a function that returns a list of attributes for a class, handling both attrs and dataclasses, and resolving stringified type annotations. This function is currently located in a compatibility module. Move this function into a new module dedicated to shared operations. After moving the function, update all import statements throughout the codebase, including tests and any re-exports, to point to the new location. The original module should no longer define or expose this function, but may import it from the new module if it still needs to use it. Ensure all tests continue to pass after this refactoring.

- attempts: 1

## v2-move-04 (move)

There is a function that checks if a callable is asynchronous. It's currently located in a general utility module. Please move this function into a newly created module dedicated to relocated operations. After moving it, update all places where this function is used throughout the entire project – including tests, type stubs, and any code where it's referenced – to import it from the new module. The original utility module should no longer define or re-export this function, but may import it from the new module if needed. Ensure all tests continue to pass after this change.

- attempts: 1

## v2-move-07 (move)

There is a utility function that parses environment variables as boolean flags. It's currently located in a general utilities file. Please move this function into a new file dedicated to relocated operations. After moving it, update all instances where this function is used throughout the entire project, including tests, type stubs, and any places where the code is embedded within strings. The original utilities file should no longer define or re-export this function, but may import it from the new location if it still needs to use it. Ensure all tests continue to pass after this refactoring.

- attempts: 1

## v2-move-10 (move)

A function exists that provides a model profile for a specific cloud provider's models. Currently, this function resides in a file focused on profiles for that provider. I need to move this function to a new file intended for relocated profile-related operations. Following the move, all usages of the function – within the codebase, tests, and string literals – must be updated to reflect its new location. The original file should no longer define or export this function, but may import it from the new file if it still depends on it. All tests should pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-move-13 (move)

There is a function that returns a model profile specifically for MoonshotAI models. This function is currently defined in a file dedicated to MoonshotAI profiles. I need to move this function to a new file designed to hold relocated operations. After moving it, update all places where this function is used – including within other modules, tests, and any string representations of the import path – to point to its new location. The original file should no longer define or expose this function, but may import it from the new file if needed. All existing tests must continue to pass after this change.

- scrubber warning: code-like token `MoonshotAI` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-move-14 (move)

There's a function that finds spider classes within a module. Currently, it's located in a utility file alongside other spider-related functions. I need to move this function into a newly created utility file dedicated to relocated operations. After the move, all places where this function is used – including tests, re-exports, and any code that imports it – must be updated to point to its new location. The original file should no longer define or expose this function, but may import it from the new file if it still needs to use it. All tests must continue to pass after this change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-move-15 (move)

When a user provides a file path and a set of variables, the system renders a template, replacing the variables in the file's content. Currently, this process sometimes fails with an import error after a recent change. I need to ensure the template rendering function is consistently available and correctly used throughout the project. This involves moving the function to a new location and updating all references to it. The user expects the system to correctly render templates as before, and all tests should pass, confirming this functionality.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-rename-07 (rename_hidden)

The system currently prepares a collection of requests from a list of conversations, saving it to a file or buffer. Users expect this process to happen reliably, and tests confirm it. I need to change how this preparation happens internally. After the change, the system should still reliably prepare collections from conversations, and all existing tests must pass. Specifically, the internal function responsible for this process needs a new name, and all parts of the system that use it must be updated to reflect this new name. The old name should no longer be used anywhere.

- attempts: 3

## v2-rename-11 (rename_hidden)

When setting up a web application route, the system currently uses a specific process to build the address for handling requests. This process is identified by a name relating to a defined area. I need to change this name to 'perform step' and update everywhere in the project where this process is used – in tests, configuration, and within the application code itself. The goal is that the application continues to correctly handle requests as before, but the internal name for this address-building process is different. All tests must pass after this change.

- flag: homonyms: `from_scope` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-rename-16 (rename)

There is a function that returns a set of strings representing available time zones. This function is used throughout the project in various places like function calls, imports, and type hints. I need to rename this function to perform_step and update all instances of its old name to the new name everywhere in the codebase, including tests, stub files, and string literals. The goal is to ensure that after the renaming, all tests continue to pass and the application functions as expected.

- flag: little to describe: no docstring and at most 3 body lines
- attempts: 2

## v2-rename-20 (rename_hidden)

The application has a function that calculates the space a piece of text will take up on the screen. This function is used in several places throughout the code, including in tests and where the output is formatted. I need to rename this function to perform_step and update all instances where it is called or referenced to use the new name. I want to ensure that no part of the code still uses the old name, and all tests continue to pass after this change. It's important that other functions with similar names are not modified.

- attempts: 2

## v2-rename-25 (rename)

The code defines a data structure representing a file uploaded as part of a multipart form. Currently, this structure is identified by a specific name. I need to rename this structure to 'Conduit' throughout the entire project. This includes all places where it's referenced – in function calls, import statements, type hints, attribute access, and within test cases. Ensure all instances of the old name are replaced with 'Conduit', and no alias remains for the original name. The application should continue to function correctly, with all tests passing after this change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-signature-06 (signature)

The method that retrieves a value from a session-scoped store currently accepts a string identifier as a positional argument. Change this so the identifier must be passed as a keyword argument. Update all places where this method is called to use keyword-style passing for this identifier. Ensure that all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-signature-13 (signature)

Currently, when reporting an issue, the code accepts the description of the problem as a regular, positional argument. I need to change this so that the description must be passed using a keyword, specifically by writing description equals some value. This change needs to be applied everywhere in the project and its tests where this description is provided. All existing tests should continue to pass after this modification.

- flag: reveals the target: the requested name `error` contains it; the task needs a neutral new name or destination (re-derive and re-gate)
- flag: signature: the parameter name stays in the request
- attempts: 2

## v2-signature-15 (signature)

A method that searches a tree for nodes currently accepts a filter condition as either a positional or keyword argument. I need to modify this so the filter condition must always be passed using its name. Update all call sites of this method to use the named argument, ensuring all tests continue to pass. The filter condition itself remains required, and its type is unchanged.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
