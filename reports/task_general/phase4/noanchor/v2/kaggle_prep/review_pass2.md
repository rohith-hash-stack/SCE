# No-anchor prompts: Pass 2

15 of 36 target tasks rewritten (8 accepted), relaxed scrubber (class names banned only as written), at most 3 tries.

## v2-rename-04 (rename_hidden) - REJECTED

Users are sometimes unable to add new instructions to the system. They expect that when they provide an instruction, it will be successfully registered and available for use. A specific function manages this registration process, and it's used in multiple parts of the application. I need to rename this function to `perform_step` and update all references to it throughout the project. This should resolve the issue where instructions are not being registered correctly, ensuring a consistent user experience.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: homonyms: `add_prompt` is defined more than once in the repository
- violation: backticks
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## v2-rename-15 (rename_hidden) - REJECTED

Sometimes, the application doesn't show dates and times in the user's preferred language. This happens when the system attempts to get the necessary language information. I need to change how the application retrieves this information. The process that finds and prepares this language data needs to be renamed to `perform_step`. Every place where the application requests this data must be updated to use the new name. The user expects to consistently see dates and times in their selected language, and all tests should still pass after this modification.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- violation: backticks

## v2-rename-18 (rename_hidden) - REJECTED

Sometimes, when defining data structures, the resulting definition is incomplete. A specific internal step responsible for finishing the definition isn't being called correctly. I need to rename this finishing step to `perform_step` and ensure every place where it's used is updated to reflect the new name. Other similar steps in different parts of the process should remain unchanged. After this change, I expect data structure definitions to be consistently complete, and all tests to continue passing.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: little to describe: no docstring and at most 3 body lines
- violation: backticks
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## v2-rename-22 (rename_hidden) - REJECTED

When a visual style is no longer needed, the system updates the displayed text. I need to change how this update is triggered. The current trigger needs to be renamed to `perform_step` throughout the entire project – in all code, tests, templates, and any files containing code snippets. The goal is to ensure that when a style is no longer needed, the text still updates correctly, and all existing tests pass, but the internal process initiating this update is now called something different. Avoid changing any other similar operations in the project.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: homonyms: `pop` is defined more than once in the repository
- violation: backticks
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## v2-signature-01 (signature) - REJECTED

A function checks if a given input represents a valid point in time. Currently, you can pass the input value directly when calling it. I need to change this so the input value *must* be explicitly identified by name when calling the function. Instead of just providing the value, you must write something like `function_name(value=...)`. Please update every call to this function to reflect this change, ensuring the application continues to work correctly and all tests pass. The input is named `value`.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request
- violation: backticks
- scrubber warning: code-like token `function_name` (not a repository name)

## v2-signature-03 (signature) - REJECTED

There's a function that identifies whether a given type is a generic type. Right now, you can call it by just providing the type you want to check. I need to enforce that you *always* specify the type using the keyword 'type', like 'type=some_type'. This change needs to be made consistently throughout the entire project and all tests must continue to succeed. A user might currently be able to call it with just the type itself, but the expectation is that the type is always explicitly named.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request
- violation: names the target `is_generic`
- scrubber warning: code-like token `some_type` (not a repository name)

## v2-signature-12 (signature) - REJECTED

There's a function that identifies whether something is a collection of items. Right now, it accepts the item to check directly as input. I need to modify it so that the item *must* be passed with a specific label. This means all calls to the function need to be updated to include that label. The function's behavior should remain unchanged – it should still correctly identify collections – and all tests must pass afterward. The item being checked is still a required input.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request
- violation: names the target `is_collection`

## v2-delete-01 (delete)

When an error occurs while processing a web request, the application currently uses an internal function to construct the error response. This leads to redundant code because the error response is already built elsewhere. Remove this internal function. Users should continue to see informative error pages when problems occur, and the application should not crash or behave unexpectedly. All tests must pass after this change.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: homonyms: `handler` is defined more than once in the repository
- flag: little to describe: no docstring and at most 3 body lines

## v2-delete-11 (delete)

When an application shuts down, resources acquired during dependency injection are supposed to be released. Currently, there's a mechanism that handles this release, especially when multiple resources need to be released at once. I need to remove this mechanism. The application should still shut down cleanly and release all necessary resources, even after this removal. The user should not observe any errors or unexpected behavior during shutdown.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## v2-move-02 (move)

A type-checking function is currently located in a module intended for compatibility purposes. This is causing confusion as it's not a compatibility concern. I need to move this function to a new module specifically for operations that have been relocated from other parts of the library. All code that uses this function – including tests, type hints, and string-based code – must be updated to reflect the new location. The original module should no longer provide this functionality, but can use it if necessary. Users expect type checking to work consistently throughout the library after this change.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: little to describe: no docstring and at most 3 body lines

## v2-rename-07 (rename_hidden)

The system currently prepares a collection of requests from a list of conversations, saving it to a file or buffer. Users expect this process to happen reliably, and tests confirm it. I need to change how this preparation happens internally. After the change, the system should still reliably prepare collections from conversations, and all existing tests must pass. Specifically, the internal function responsible for this process needs a new name, and all parts of the system that use it must be updated to reflect this new name. The old name should no longer be used anywhere.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected

## v2-rename-11 (rename_hidden)

When setting up a web application route, the system currently uses a specific process to build the address for handling requests. This process is identified by a name relating to a defined area. I need to change this name to 'perform step' and update everywhere in the project where this process is used – in tests, configuration, and within the application code itself. The goal is that the application continues to correctly handle requests as before, but the internal name for this address-building process is different. All tests must pass after this change.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: homonyms: `from_scope` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## v2-rename-14 (rename_hidden)

The application sometimes fails to correctly interpret version numbers when they are built from individual components instead of being parsed from a string. This happens when creating a version object programmatically. I need a change that ensures version objects are consistently created with the correct values when built piece by piece. Specifically, the method used to assemble these versions needs to be renamed to 'perform step', and all places where that assembly process is invoked must be updated to use the new name. The goal is to fix the incorrect version interpretation and ensure all tests pass after the change. Other version-building processes should not be affected.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## v2-signature-07 (signature)

Currently, when sending a message to the client, the type of message is passed as a regular argument. I need this argument to become keyword-only, meaning it must be specified by name when calling the function. Update all places where this message type is passed to ensure it's done using the keyword argument syntax. All existing tests should continue to pass after this change.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request

## v2-signature-14 (signature)

There's a function that validates a JSON schema. Currently, you can pass the schema to be validated either as the first positional argument, or by naming the argument. I need to change this so the schema must *always* be passed by name. Update all places where this function is called to use the named argument, ensuring all tests continue to pass. The schema argument is still required.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
