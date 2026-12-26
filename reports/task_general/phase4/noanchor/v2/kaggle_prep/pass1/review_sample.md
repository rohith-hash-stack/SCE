# No-anchor prompts: review sample

15 of 15 accepted prompts (30 generated, 15 rejected by the scrubber), drawn with seed 907.

## v2-delete-07 (delete)

There is a script that sets up a server, discovers skills available on it, and downloads them to a temporary directory. The script includes a function that orchestrates this entire process, printing output to the console as it goes. Remove this orchestration function. The remaining functionality, including skill discovery and downloading, should still work correctly and all tests should continue to pass.

- flag: homonyms: `main` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-10 (delete)

There's a piece of code that checks if a streaming option is enabled in the input parameters when making a request to an external service. If it is, it flags the expected response format as needing to handle streaming data. This functionality is no longer needed, so please remove it. Ensure that all existing tests continue to pass after removing this check and flagging behaviour.

- flag: homonyms: `_register_streaming_from_kwargs` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-12 (delete)

A property provides access to a dictionary containing contextual information from a parent object that defines data structure. This property is no longer needed and should be removed. After removal, all existing tests must continue to pass without any changes. The property is part of a definition for a data type.

- attempts: 2

## v2-delete-20 (delete)

The system includes a feature that converts a series generation expression into SQL compatible with a specific data warehouse. This conversion involves handling the inclusivity or exclusivity of the series' end value. I need to remove this conversion feature completely, ensuring that all existing tests still pass after the removal. The code currently defines a function to perform this conversion.

- flag: homonyms: `generateseries_sql` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-delete-21 (delete)

There is a function that iterates through all expressions within a given expression and potentially adds type information to each one. This function is no longer needed. Remove it, but ensure that all existing tests continue to pass after the removal. The function currently exists within a module responsible for adding type information during optimization.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-move-03 (move)

There is a utility function that performs a deep copy of a type, substituting values from a provided mapping. This function is currently located in a module that also contains other generic type handling logic. Move this deep copy function into a new, dedicated module. After moving it, update all places where the function is used – including in tests, other modules, and any string literals – to import it from the new module. The original module should no longer define or expose this function, but may import it from the new module if needed. Ensure all tests continue to pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-move-04 (move)

There is a function that checks if a callable is asynchronous. It's currently located in a general utility module. Please move this function into a newly created module dedicated to relocated operations. After moving it, update all places where this function is used throughout the entire project – including tests, type stubs, and any code where it's referenced – to import it from the new module. The original utility module should no longer define or re-export this function, but may import it from the new module if needed. Ensure all tests continue to pass after this change.

- attempts: 1

## v2-move-07 (move)

There is a utility function that parses environment variables as boolean flags. It's currently located in a general utilities file. Please move this function into a new file dedicated to relocated operations. After moving it, update all instances where this function is used throughout the entire project, including tests, type stubs, and any places where the code is embedded within strings. The original utilities file should no longer define or re-export this function, but may import it from the new location if it still needs to use it. Ensure all tests continue to pass after this refactoring.

- attempts: 1

## v2-move-12 (move)

A function retrieves a model profile for a specific model. It's currently defined in a file within a directory for model profiles. I need to move this function to a new file within that same directory. After the move, update all uses of this function throughout the entire project – including tests, re-exports, and any occurrences within strings or stub files – to reflect its new location. The original file should no longer define or re-export it, but may import it if needed.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-move-14 (move)

There's a function that finds spider classes within a module. Currently, it's located in a utility file alongside other spider-related functions. I need to move this function into a newly created utility file dedicated to relocated operations. After the move, all places where this function is used – including tests, re-exports, and any code that imports it – must be updated to point to its new location. The original file should no longer define or expose this function, but may import it from the new file if it still needs to use it. All tests must continue to pass after this change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-move-16 (move)

There is a utility function that converts a string or number to an integer, returning None if the conversion fails or the number is too large. This function is currently defined in a general helper module. I need to move this function into a new, dedicated module for numerical operations. After moving it, update all places where this function is used throughout the project, including tests and any re-exports, to import it from the new module. The original helper module should no longer contain or re-export this function, but may import it from the new module if it still needs to use it.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-rename-20 (rename_hidden)

The application has a function that calculates the space a piece of text will take up on the screen. This function is used in several places throughout the code, including in tests and where the output is formatted. I need to rename this function to perform_step and update all instances where it is called or referenced to use the new name. I want to ensure that no part of the code still uses the old name, and all tests continue to pass after this change. It's important that other functions with similar names are not modified.

- attempts: 2

## v2-signature-11 (signature)

There is a function that creates a new model based on a provided Pydantic model. Currently, the Pydantic model is passed as the first argument to this function. I need to change this so that the Pydantic model must be passed using a keyword argument. Update all places where this function is called to use the keyword argument instead of passing it positionally. Ensure all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-13 (signature)

Currently, when reporting an issue, the code accepts the description of the problem as a regular, positional argument. I need to change this so that the description must be passed using a keyword, specifically by writing description equals some value. This change needs to be applied everywhere in the project and its tests where this description is provided. All existing tests should continue to pass after this modification.

- flag: reveals the target: the requested name `error` contains it; the task needs a neutral new name or destination (re-derive and re-gate)
- flag: signature: the parameter name stays in the request
- attempts: 2

## v2-signature-16 (signature)

The function that creates a string from a mapping or iterable currently accepts its input as a positional argument. Change this so that the input must be passed as a keyword argument. Update all places where this function is called to use the keyword argument instead of a positional one. The overall behaviour of the function and the application should remain the same, and all tests should continue to pass after the change.

- flag: signature: the parameter name stays in the request
- attempts: 1
