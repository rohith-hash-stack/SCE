# No-anchor prompts: review sample

25 of 43 accepted prompts (75 generated, 32 rejected by the scrubber), drawn with seed 907.

## v2-delete-07 (delete)

There is a script that sets up a server, discovers skills available on it, and downloads them to a temporary directory. The script includes a function that orchestrates this entire process, printing output to the console as it goes. Remove this orchestration function. The remaining functionality, including skill discovery and downloading, should still work correctly and all tests should continue to pass.

- flag: homonyms: `main` is defined more than once in the repository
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

## v2-delete-21 (delete)

There is a function that iterates through all expressions within a given expression and potentially adds type information to each one. This function is no longer needed. Remove it, but ensure that all existing tests continue to pass after the removal. The function currently exists within a module responsible for adding type information during optimization.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-22 (delete)

The system currently has a function that parses a partitioning specification, extracting the start, end, and interval values. This function is used when defining how data is divided into segments. The function should be removed, but the rest of the system must continue to function correctly, and all existing tests must still pass after the removal. It's unclear if other parts of the code depend on the values returned by this function, or if the parsing logic is duplicated elsewhere.

- flag: writer: ambiguous (It is not clear how the parsing logic is used elsewhere, or if removing this function requires changes to other parts of the code.)
- attempts: 1

## v2-move-03 (move)

There is a utility function that performs a deep copy of a type, substituting values from a provided mapping. This function is currently located in a module that also contains other generic type handling logic. Move this deep copy function into a new, dedicated module. After moving it, update all places where the function is used – including in tests, other modules, and any string literals – to import it from the new module. The original module should no longer define or expose this function, but may import it from the new module if needed. Ensure all tests continue to pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-move-04 (move)

There is a function that checks if a callable is asynchronous. It's currently located in a general utility module. Please move this function into a newly created module dedicated to relocated operations. After moving it, update all places where this function is used throughout the entire project – including tests, type stubs, and any code where it's referenced – to import it from the new module. The original utility module should no longer define or re-export this function, but may import it from the new module if needed. Ensure all tests continue to pass after this change.

- attempts: 1

## v2-move-06 (move)

There's a function that currently lives in the main connection module that always raises a runtime error. This function is used in a few places throughout the project, including in tests and potentially in string-based code or type stubs. I need to move this function into a newly created module dedicated to relocated operations. After moving it, I need to update all import statements that use this function to point to its new location. The original module should no longer define or re-export this function, but may import it from the new module if it still needs to use it. All tests must continue to pass after this change.

- attempts: 1

## v2-move-08 (move)

There is a function that generates a unique name based on a base name and a set of existing names. This function is currently located in a general utility module. Please move this function into a new, dedicated utility module. After moving it, update all places where this function is used throughout the entire project – including tests, type stubs, and any string-based code – to import it from the new module. The original module should no longer define or re-export this function, but may import it from the new module if needed. Ensure all tests continue to pass after this change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-move-09 (move)

There is a function that splits a string into sections of text and sections marked as 'thinking'. This function is currently defined in a module alongside other related functions. Move this specific function into a new module named pydantic_ai_slim/pydantic_ai/relocated_ops.py. After moving it, update all places where this function is used throughout the project – including in tests, other modules, and any string-based references – to import it from this new module. The original module should no longer define or re-export this function, but may import it from the new module if needed.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-move-10 (move)

A function exists that provides a model profile for a specific cloud provider's models. Currently, this function resides in a file focused on profiles for that provider. I need to move this function to a new file intended for relocated profile-related operations. Following the move, all usages of the function – within the codebase, tests, and string literals – must be updated to reflect its new location. The original file should no longer define or export this function, but may import it from the new file if it still depends on it. All tests should pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-move-11 (move)

A function that provides a profile for a specific type of AI model is currently located in a file within the profiles directory. I need to move this function to a new file, also within the profiles directory. Following the move, all uses of the function – in other modules, tests, and generated code – must be updated to reflect its new location. The original file should no longer define or expose this function, but may import it from the new file if needed. All tests must pass after this change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-move-12 (move)

A function retrieves a model profile for a specific model. It's currently defined in a file within a directory for model profiles. I need to move this function to a new file within that same directory. After the move, update all uses of this function throughout the entire project – including tests, re-exports, and any occurrences within strings or stub files – to reflect its new location. The original file should no longer define or re-export it, but may import it if needed.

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

## v2-rename-01 (rename)

There is a function that takes a tuple and a class, and constructs an instance of that class from the tuple's values, using the class's fields to guide the conversion. This function is used in multiple places throughout the project. I need to rename this function to 'perform_step' and update all references to the old name everywhere in the codebase, including tests, type hints, and any generated files. The goal is to ensure that no code still uses the original function name after the change.

- attempts: 1

## v2-rename-08 (rename)

The system currently uses a class representing a callable function with a defined type. This class is used throughout the project in various places like function calls, type hints, and within tests. I need to rename this class to 'Conduit' and update every instance of its usage across the entire codebase. This includes updating all imports, references, and any places where the class is mentioned, such as in test cases or type annotations. The goal is to completely replace the old name with the new one, ensuring all tests continue to pass after the change.

- flag: little to describe: no docstring and at most 3 body lines
- attempts: 1

## v2-rename-16 (rename)

There is a function that returns a set of strings representing available time zones. This function is used throughout the project in various places like function calls, imports, and type hints. I need to rename this function to perform_step and update all instances of its old name to the new name everywhere in the codebase, including tests, stub files, and string literals. The goal is to ensure that after the renaming, all tests continue to pass and the application functions as expected.

- flag: little to describe: no docstring and at most 3 body lines
- attempts: 2

## v2-rename-20 (rename_hidden)

The application has a function that calculates the space a piece of text will take up on the screen. This function is used in several places throughout the code, including in tests and where the output is formatted. I need to rename this function to perform_step and update all instances where it is called or referenced to use the new name. I want to ensure that no part of the code still uses the old name, and all tests continue to pass after this change. It's important that other functions with similar names are not modified.

- attempts: 2

## v2-signature-02 (signature)

There is a function that takes a floating-point number representing a timestamp and normalizes it, converting it from milliseconds or microseconds to seconds if necessary. Currently, this function accepts the timestamp as a positional argument. I need to modify the function so that the timestamp must be passed as a keyword argument. This change must be applied to every place in the code and tests where the timestamp is passed to this function. All tests should continue to pass after this modification.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-05 (signature)

The authorization check function currently accepts the context as a positional argument. Change this so that the context must be passed as a keyword argument. Update all places where this function is called to use the keyword argument syntax when providing the context. Ensure that all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-signature-11 (signature)

There is a function that creates a new model based on a provided Pydantic model. Currently, the Pydantic model is passed as the first argument to this function. I need to change this so that the Pydantic model must be passed using a keyword argument. Update all places where this function is called to use the keyword argument instead of passing it positionally. Ensure all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-15 (signature)

A method that searches a tree for nodes currently accepts a filter condition as either a positional or keyword argument. I need to modify this so the filter condition must always be passed using its name. Update all call sites of this method to use the named argument, ensuring all tests continue to pass. The filter condition itself remains required, and its type is unchanged.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-signature-17 (signature)

The code takes a string and parses it into a dictionary, splitting key-value pairs. Currently, the input string is passed as a positional argument. Change this so the input string must be passed as a keyword argument. Update all places where this function is called to use the keyword argument instead of a positional one, ensuring all tests continue to pass after the change.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-18 (signature)

There is a function that checks if a hostname is trusted, and it accepts an optional list of domains to consider trusted. Currently, this list can be provided either as a positional or keyword argument. I need to enforce that this list must always be passed as a keyword argument. This requires updating all call sites to use the keyword argument syntax. Ensure all existing tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
