# No-anchor prompts: flagged and rejected

11 tasks: every rejection, every writer-ambiguous answer, and every mechanical flag (multi-site fix, signature, homonyms, little to describe, reveals the target).

## v2-delete-01 (delete) - REJECTED

When an error happens while processing a web request, a function is dynamically created inside another function to handle the error and send a response. This inner function receives the incoming request and passes it to an error handling routine. I need to remove this dynamically created function. The error handling process should still work correctly, and all tests must pass after the removal. How can I refactor the code to eliminate the need for this inner function while preserving the existing behavior?

- flag: homonyms: `handler` is defined more than once in the repository
- flag: little to describe: no docstring and at most 3 body lines
- violation: names a function that must change: `Request`
- violation: names a function that must change: `_handle`
- attempts: 2

## v2-move-02 (move) - REJECTED

A function determines if a type is considered 'bare' based on its attributes. This function is currently located in a compatibility module. I need to move this function to a new module dedicated to relocated operations. Following the move, update all usages of this function throughout the entire project – including tests, type stubs, and any code referencing it – to point to its new location. The original compatibility module should no longer define or expose this function, but may import it from the new module if necessary. All tests must continue to pass after this refactoring.

- flag: little to describe: no docstring and at most 3 body lines
- violation: names the target `is_bare`
- violation: names a function that must change: `is_bare`
- attempts: 2

## v2-rename-04 (rename_hidden) - REJECTED

A component within a provider is responsible for incorporating new instructions, which can be provided as structured data or through decorated functions. This process is triggered by a specific function that needs to be renamed to `perform_step`. Please update all uses of this function – including calls, references, and occurrences in tests, strings, and templates – to reflect the new name. The goal is to ensure the same functionality is achieved with the updated naming, and all tests remain functional.

- flag: homonyms: `add_prompt` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## v2-rename-07 (rename_hidden) - REJECTED

The application has a function that takes a list of message conversations, an optional file path, maximum tokens, and temperature as input. It then creates a batch request file or a buffer containing these messages, saving each message as a separate request within the batch. Currently, this function is called in multiple places throughout the codebase. I need you to rename this function to `perform_step` and update all instances where it is called or referenced, including tests and any template or string-based uses, to reflect this change. The goal is to ensure that the application continues to function correctly after the rename, and all tests pass.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## v2-rename-14 (rename_hidden) - REJECTED

There's a mechanism for building a version object from its individual components. This is currently done using a method that takes epoch, release, pre-release, and other versioning details as input. I need this method renamed to 'perform step'.  Please update every call and reference to this method throughout the entire project, including tests, stub files, and string literals. The goal is to ensure that no code uses the old method name. After the change, all tests must still pass. Be careful to only modify this specific method; other functions with similar names in different parts of the code should not be affected.

- violation: names the target `from_parts`
- violation: names the target `Version`
- violation: names a function that must change: `Version`
- attempts: 2

## v2-rename-15 (rename_hidden) - REJECTED

There's a function that handles loading locale information, accepting either a locale string or an existing locale object and returning a locale object. This function is called in many places throughout the project. I need to rename this function to `perform_step` and update every call and reference to it across the entire codebase, including tests and any other files where it appears. The old function name should be completely removed. All tests must continue to pass after this change.

- violation: names the target `load`
- violation: names the target `Locale`
- violation: names a function that must change: `Locale`
- violation: names a function that must change: `locale`
- violation: backticks
- attempts: 2

## v2-signature-01 (signature) - REJECTED

There is a function that checks if a given input is a valid timestamp. Currently, the input can be passed as a positional argument. I need to modify this so the input must be passed using a keyword. This change should be applied to every place in the project and its tests where this function is called, updating the calls to use the keyword argument syntax. All existing tests must continue to pass after this change.

- flag: signature: the parameter name stays in the request
- violation: names the target `is_timestamp`
- attempts: 2

## v2-signature-03 (signature) - REJECTED

A function determines if a provided type is a generic type. The type being checked is currently passed as a positional argument. I need to change this so the type is always passed as a keyword argument named 'type'. This requires updating all calls to this function across the codebase and tests. All tests must still pass after the change.

- flag: signature: the parameter name stays in the request
- violation: names the target `is_generic`
- attempts: 2

## v2-signature-07 (signature) - REJECTED

Currently, when informing a connected client about an event, the notification object is passed as a regular, positional argument. I need this argument to become keyword-only, meaning callers must explicitly specify `notification=...`. Please update all places where a notification is sent to reflect this change, ensuring that the tests continue to pass after the modification. The notification object itself remains a required argument.

- flag: signature: the parameter name stays in the request
- violation: names a function that must change: `Client`
- violation: backticks
- attempts: 2

## v2-delete-07 (delete)

There is a script that sets up a server, discovers skills available on it, and downloads them to a temporary directory. The script includes a function that orchestrates this entire process, printing output to the console as it goes. Remove this orchestration function. The remaining functionality, including skill discovery and downloading, should still work correctly and all tests should continue to pass.

- flag: homonyms: `main` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-signature-11 (signature)

There is a function that creates a new model based on a provided Pydantic model. Currently, the Pydantic model is passed as the first argument to this function. I need to change this so that the Pydantic model must be passed using a keyword argument. Update all places where this function is called to use the keyword argument instead of passing it positionally. Ensure all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- attempts: 1
