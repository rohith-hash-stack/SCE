# No-anchor prompts: flagged and rejected

57 tasks: every rejection, every writer-ambiguous answer, and every mechanical flag (multi-site fix, signature, homonyms, little to describe, reveals the target).

## v2-delete-03 (delete) - REJECTED

A tool creation function contains a nested function that finds tools matching a given text query. This nested function returns a list of tool definitions or a string. I need to remove this nested search function, but all existing tests must still pass. The tool creation process should remain functional after the removal.

- flag: homonyms: `search` is defined more than once in the repository
- violation: names the target `search`
- violation: names the target `CodeMode`
- violation: names a function that must change: `Search`
- violation: names a function that must change: `search`
- attempts: 2

## v2-delete-06 (delete) - REJECTED

The server has a feature that allows retrieval of a list of available prompts. This functionality is no longer required. Please remove the code responsible for listing these prompts, ensuring that all existing tests still pass after the removal. I don't have enough information to describe this unambiguously, as there might be other functions that also list prompts.

- flag: homonyms: `list_prompts` is defined more than once in the repository
- flag: writer: ambiguous (Multiple functions might list prompts.)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `list_prompts` (every word of it)
- attempts: 2

## v2-delete-16 (delete) - REJECTED

There is a function that determines if a class is a standard library dataclass, excluding those created with a specific framework. It checks if a given class is a dataclass, and then verifies it doesn't have a particular attribute that identifies it as belonging to that framework. It also confirms that the class's declared attributes are consistent with its dataclass fields. Please remove this function, ensuring all tests still pass.

- flag: homonyms: `is_builtin_dataclass` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: copies text from the code: if a class is a
- attempts: 2

## v2-delete-19 (delete) - REJECTED

A component exists that dynamically evaluates a string expression using a potentially unsafe built-in function, within a provided context. This component needs to be removed from the codebase. The removal must not cause any existing tests to fail, indicating that the functionality it provided is no longer needed or is handled elsewhere. The component takes an expression and a context as input and produces an output based on the evaluation.

- flag: homonyms: `evaluate` is defined more than once in the repository
- flag: little to describe: no docstring and at most 3 body lines
- violation: names the target `evaluate` (every word of it)
- attempts: 2

## v2-delete-24 (delete) - REJECTED

An HTTP response object has a property that provides access to and modification of a specific header related to the range of content being sent. This property returns a dedicated object representing that header's value. Remove this property, ensuring that all existing tests still pass without modification.

- flag: homonyms: `content_range` is defined more than once in the repository
- violation: names the target `content_range`
- violation: names the target `Response`
- violation: names a function that must change: `Response`
- violation: names a function that must change: `to_header`
- attempts: 2

## v2-delete-25 (delete) - REJECTED

There is a method that, when called on an object, is supposed to return a mutable mapping. However, it always raises a `NotImplementedError`. Remove this method. The application should continue to function correctly, and all existing tests should still pass after the removal.

- flag: homonyms: `lookup` is defined more than once in the repository
- flag: little to describe: no docstring and at most 3 body lines
- scrubber warning: code-like token `NotImplementedError` (not a repository name)
- violation: backticks
- attempts: 2

## v2-delete-27 (delete) - REJECTED

The application currently limits the size of incoming request data when it's accessed as a stream, to protect against denial-of-service attacks. Remove this size limitation. The application should continue to process requests without errors, and all existing tests must still pass. Ensure that removing this protection doesn't create new security issues related to handling potentially very large requests.

- violation: names a function that must change: `Request`
- violation: names a function that must change: `application`
- violation: names a function that must change: `stream`
- attempts: 2

## v2-move-15 (move) - REJECTED

There's a function that renders a template file, replacing variables within it and optionally renaming the file if it has a `.tmpl` extension. This function is currently located in a utility module. I need to move this function into a newly created utility module called `scrapy/utils/relocated_ops.py`. After moving it, I need to update all places where this function is imported and used throughout the entire project, including tests and any re-exports, so they point to the new location. The original module should no longer define or expose this function, but may import it from the new module if needed. All existing tests must continue to pass after this change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## v2-rename-02 (rename) - REJECTED

The code generates a function to distinguish between different classes based on their attributes. Currently, this function is named in a way that doesn't clearly reflect its purpose as a processing step. I need this function's name changed to `perform_step` throughout the entire codebase, including all calls, imports, type hints, and test cases. The function accepts a converter, a list of classes, a boolean indicating literal usage, and overrides as input, returning a callable that maps input data to a class or None. Ensure all instances of the old name are replaced and that the tests continue to pass after the change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## v2-rename-03 (rename) - REJECTED

The system authenticates users with a component responsible for handling OAuth flows. This component's name should be updated to `Conduit` everywhere in the codebase. This includes all places where it is referenced: in import statements, class definitions, variable assignments, type hints, and within tests. Ensure all references to the previous name are removed and that all tests continue to pass after this change. The component manages the OAuth process, including opening a browser for authorization and handling the callback.

- violation: names the target `OAuth`
- violation: names a function that must change: `OAuth`
- violation: backticks
- attempts: 2

## v2-rename-04 (rename_hidden) - REJECTED

Users are sometimes unable to add new instructions to the system. They expect that when they provide an instruction, it will be successfully registered and available for use. A specific function manages this registration process, and it's used in multiple parts of the application. I need to rename this function to `perform_step` and update all references to it throughout the project. This should resolve the issue where instructions are not being registered correctly, ensuring a consistent user experience.

- flag: homonyms: `add_prompt` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 3

## v2-rename-05 (rename_hidden) - REJECTED

A provider has a method that processes incoming items, which can be either pre-defined data structures or functions intended to be turned into data structures. The method also handles enabling or disabling these items. I need this method's functionality to be renamed to `perform_step`. Update all uses of the method throughout the codebase – calls, references, and tests – to reflect this change. Ensure that all tests pass after the renaming.

- flag: homonyms: `add_resource` is defined more than once in the repository
- violation: backticks
- attempts: 2

## v2-rename-06 (rename_hidden) - REJECTED

A provider has a function that incorporates new functionality into its managed components. It can accept pre-built components or process decorated functions to create them, handling configuration details like enabling, disabling, and metadata. I need this function renamed to `perform_step` and all uses of the original name updated across the entire project, including tests and any places where the name appears as a string. The existing functionality should remain unchanged, and all tests must still pass after the renaming.

- flag: homonyms: `add_tool` is defined more than once in the repository
- violation: backticks
- attempts: 2

## v2-rename-12 (rename) - REJECTED

There's a function that registers a method to be invoked before data is deserialized. This function currently has a name that suggests it happens before loading, but it's more generally a step in the processing. Rename this function to `perform_step`. Ensure that all references to the old name are updated throughout the codebase, including in tests and any generated files. The functionality should remain exactly the same, and all tests must continue to pass after the change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## v2-rename-15 (rename_hidden) - REJECTED

Sometimes, the application doesn't show dates and times in the user's preferred language. This happens when the system attempts to get the necessary language information. I need to change how the application retrieves this information. The process that finds and prepares this language data needs to be renamed to `perform_step`. Every place where the application requests this data must be updated to use the new name. The user expects to consistently see dates and times in their selected language, and all tests should still pass after this modification.

- violation: backticks
- attempts: 3

## v2-rename-17 (rename_hidden) - REJECTED

A property retrieves the last configuration wrapper from a stack. This property is used throughout the project, including in tests and potentially in generated code. Rename this property to `perform_step` and update all references to the old name. Ensure all tests pass after the change, and that no instances of the old name remain. Other similarly named elements elsewhere in the codebase should not be modified.

- flag: little to describe: no docstring and at most 3 body lines
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 2

## v2-rename-18 (rename_hidden) - REJECTED

Sometimes, when defining data structures, the resulting definition is incomplete. A specific internal step responsible for finishing the definition isn't being called correctly. I need to rename this finishing step to `perform_step` and ensure every place where it's used is updated to reflect the new name. Other similar steps in different parts of the process should remain unchanged. After this change, I expect data structure definitions to be consistently complete, and all tests to continue passing.

- flag: little to describe: no docstring and at most 3 body lines
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 3

## v2-rename-19 (rename_hidden) - REJECTED

A class includes a method that validates a status value, raising an error if it's invalid. This method is called from various parts of the project, and its functionality is also tested. Rename this validation method to `perform_step` and update all calls to it throughout the codebase, including tests, to use the new name. Ensure all tests pass after the change and that no instances of the old method name remain. Only this specific validation method should be renamed; other code using the name `check` should be left as is.

- violation: names the target `check`
- violation: names the target `GraphNodeStatusError`
- violation: backticks
- attempts: 2

## v2-rename-21 (rename) - REJECTED

A method creates a default style instance. Its current name implies it returns nothing, which is misleading; it actually returns a pre-defined style. I need to rename this method to `perform_step` and update every use of the old name throughout the project, including tests and any generated files. The application should function identically after this change, and all tests must continue to pass. I'm unsure if there are multiple places this default style creation happens, potentially with the same logic.

- flag: writer: ambiguous (It's unclear if the default style is created in multiple places with the same underlying logic, which could make the rename more complex.)
- violation: names the target `null`
- violation: names the target `Style`
- violation: names a function that must change: `Style`
- violation: backticks
- attempts: 2

## v2-rename-22 (rename_hidden) - REJECTED

When a visual style is no longer needed, the system updates the displayed text. I need to change how this update is triggered. The current trigger needs to be renamed to `perform_step` throughout the entire project – in all code, tests, templates, and any files containing code snippets. The goal is to ensure that when a style is no longer needed, the text still updates correctly, and all existing tests pass, but the internal process initiating this update is now called something different. Avoid changing any other similar operations in the project.

- flag: homonyms: `pop` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: backticks
- attempts: 3

## v2-rename-23 (rename_hidden) - REJECTED

A function parses a string, typically from an HTTP header, and constructs an object based on its content. This function is used in several places across the codebase. I need to rename this function to `perform_step` and ensure all calls and references to the original function name are updated accordingly, including within tests and string literals. Other functions with similar names should remain unchanged. All tests must still pass after this change.

- flag: homonyms: `from_header` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `from_header` (every word of it)
- violation: backticks
- attempts: 2

## v2-rename-24 (rename_hidden) - REJECTED

There is a function that adds a rule or factory to a mapping and binds it. This function is used throughout the project, including in tests. I need to rename this function to `perform_step` and update all usages of the old name to the new name. This includes calls, references, and uses within tests, templates, stub files, and strings. All tests must continue to pass after the change. Other functions named `add` elsewhere in the project should remain unchanged.

- flag: homonyms: `add` is defined more than once in the repository
- violation: names the target `add`
- violation: names the target `Map`
- violation: backticks
- attempts: 2

## v2-rename-25 (rename) - REJECTED

The code defines a data class representing a file uploaded as part of a multipart form. This class is used throughout the project for handling file uploads and related operations. I need to rename this data class to `Conduit`. Please update all instances of the original name throughout the entire project, including all references in code, tests, and type hints. Ensure no code continues to refer to the original name. The tests should continue to pass after this change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `File`
- violation: backticks
- attempts: 2

## v2-signature-01 (signature) - REJECTED

A function checks if a given input represents a valid point in time. Currently, you can pass the input value directly when calling it. I need to change this so the input value *must* be explicitly identified by name when calling the function. Instead of just providing the value, you must write something like `function_name(value=...)`. Please update every call to this function to reflect this change, ensuring the application continues to work correctly and all tests pass. The input is named `value`.

- flag: signature: the parameter name stays in the request
- scrubber warning: code-like token `function_name` (not a repository name)
- violation: backticks
- attempts: 3

## v2-signature-03 (signature) - REJECTED

There's a function that identifies whether a given type is a generic type. Right now, you can call it by just providing the type you want to check. I need to enforce that you *always* specify the type using the keyword 'type', like 'type=some_type'. This change needs to be made consistently throughout the entire project and all tests must continue to succeed. A user might currently be able to call it with just the type itself, but the expectation is that the type is always explicitly named.

- flag: signature: the parameter name stays in the request
- scrubber warning: code-like token `some_type` (not a repository name)
- violation: names the target `is_generic`
- attempts: 3

## v2-signature-04 (signature) - REJECTED

There is a function that generates a mapping of type variables to actual types. Currently, when calling this function, a dictionary representing an existing mapping can be passed as a positional argument. I need to change this so that the existing mapping must be passed using a keyword, specifically by writing `old_mapping=...`. Update all calls to this function throughout the codebase and its tests to use this keyword argument. Ensure all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `generate_mapping` (every word of it)
- violation: backticks
- attempts: 2

## v2-signature-09 (signature) - REJECTED

There is a function that verifies if a mode is correctly associated with a provider. Currently, the mode can be passed as a standard argument. I need to modify this so the mode must be passed using a keyword, specifically named 'mode'. This change needs to be applied to every call of this function throughout the codebase and tests, and all tests must still pass. The accepted values for the mode are defined by the `mode` enumeration.

- flag: signature: the parameter name stays in the request
- violation: backticks
- attempts: 2

## v2-signature-12 (signature) - REJECTED

There's a function that identifies whether something is a collection of items. Right now, it accepts the item to check directly as input. I need to modify it so that the item *must* be passed with a specific label. This means all calls to the function need to be updated to include that label. The function's behavior should remain unchanged – it should still correctly identify collections – and all tests must pass afterward. The item being checked is still a required input.

- flag: signature: the parameter name stays in the request
- violation: names the target `is_collection`
- attempts: 3

## v2-delete-01 (delete)

When an error occurs while processing a web request, the application currently uses an internal function to construct the error response. This leads to redundant code because the error response is already built elsewhere. Remove this internal function. Users should continue to see informative error pages when problems occur, and the application should not crash or behave unexpectedly. All tests must pass after this change.

- flag: homonyms: `handler` is defined more than once in the repository
- flag: little to describe: no docstring and at most 3 body lines
- attempts: 2

## v2-delete-02 (delete)

There is a function that takes a list of routes and returns the same list unchanged. This function is used to allow authentication providers to modify the standard routes. It is no longer needed, so please remove it. Ensure that all existing tests continue to pass after removing this functionality.

- flag: homonyms: `customize_auth_routes` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-04 (delete)

The system currently preloads capabilities from a backend service when the server starts up. This involves connecting to the backend and retrieving information about its features. This preloading process is causing issues, and is no longer needed. Please remove the code that handles this startup preloading of backend capabilities, ensuring that all existing tests continue to pass after the removal.

- flag: homonyms: `lifespan` is defined more than once in the repository
- attempts: 1

## v2-delete-05 (delete)

There is a property that returns the object itself. It's intended for backwards compatibility with older versions of the software, and logs a warning when accessed. This property is no longer needed and should be removed. Ensure that all existing tests continue to pass after removing it.

- flag: homonyms: `settings` is defined more than once in the repository
- attempts: 1

## v2-delete-07 (delete)

There is a script that sets up a server, discovers skills available on it, and downloads them to a temporary directory. The script includes a function that orchestrates this entire process, printing output to the console as it goes. Remove this orchestration function. The remaining functionality, including skill discovery and downloading, should still work correctly and all tests should continue to pass.

- flag: homonyms: `main` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-09 (delete)

There is a function within a handler class that takes a response model, a response, and a parsed object as input. It handles different types of parsed objects, like iterables, parallel models, adapters, and base models, and returns a modified version of the parsed object. This function should be removed, but all existing tests should continue to pass after the removal.

- flag: homonyms: `_finalize_parsed_result` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-10 (delete)

There's a piece of code that checks if a streaming option is enabled in the input parameters when making a request to an external service. If it is, it flags the expected response format as needing to handle streaming data. This functionality is no longer needed, so please remove it. Ensure that all existing tests continue to pass after removing this check and flagging behaviour.

- flag: homonyms: `_register_streaming_from_kwargs` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-delete-13 (delete)

A function exists that verifies the number of arguments given when defining a model. It compares the actual number of arguments to the expected number, as stored in the model's internal data. If there's a mismatch, it throws an error. Remove this argument-counting function, but make sure all the tests still work correctly afterward.

- flag: homonyms: `check_parameters_count` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-delete-17 (delete)

There is a function that constructs a dictionary of additional parameters to send to a large language model, based on a user's specified 'thinking' preference and the model's profile. This function handles different model providers like Anthropic, OpenAI, and Qwen, translating the user's preference into the provider's specific parameter format. Remove this function. The rest of the application should continue to work as before, and all existing tests should still pass.

- flag: homonyms: `_translate_thinking` is defined more than once in the repository
- scrubber warning: code-like token `OpenAI` (not a repository name)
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

## v2-delete-22 (delete)

The system currently has a function that parses a partitioning specification, extracting the start, end, and interval values. This function is used when defining how data is divided into segments. The function should be removed, but the rest of the system must continue to function correctly, and all existing tests must still pass after the removal. It's unclear if other parts of the code depend on the values returned by this function, or if the parsing logic is duplicated elsewhere.

- flag: writer: ambiguous (It is not clear how the parsing logic is used elsewhere, or if removing this function requires changes to other parts of the code.)
- attempts: 1

## v2-move-02 (move)

A type-checking function is currently located in a module intended for compatibility purposes. This is causing confusion as it's not a compatibility concern. I need to move this function to a new module specifically for operations that have been relocated from other parts of the library. All code that uses this function – including tests, type hints, and string-based code – must be updated to reflect the new location. The original module should no longer provide this functionality, but can use it if necessary. Users expect type checking to work consistently throughout the library after this change.

- flag: little to describe: no docstring and at most 3 body lines
- attempts: 2

## v2-rename-08 (rename)

The system currently uses a class representing a callable function with a defined type. This class is used throughout the project in various places like function calls, type hints, and within tests. I need to rename this class to 'Conduit' and update every instance of its usage across the entire codebase. This includes updating all imports, references, and any places where the class is mentioned, such as in test cases or type annotations. The goal is to completely replace the old name with the new one, ensuring all tests continue to pass after the change.

- flag: little to describe: no docstring and at most 3 body lines
- attempts: 1

## v2-rename-11 (rename_hidden)

When setting up a web application route, the system currently uses a specific process to build the address for handling requests. This process is identified by a name relating to a defined area. I need to change this name to 'perform step' and update everywhere in the project where this process is used – in tests, configuration, and within the application code itself. The goal is that the application continues to correctly handle requests as before, but the internal name for this address-building process is different. All tests must pass after this change.

- flag: homonyms: `from_scope` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-rename-16 (rename)

There is a function that returns a set of strings representing available time zones. This function is used throughout the project in various places like function calls, imports, and type hints. I need to rename this function to perform_step and update all instances of its old name to the new name everywhere in the codebase, including tests, stub files, and string literals. The goal is to ensure that after the renaming, all tests continue to pass and the application functions as expected.

- flag: little to describe: no docstring and at most 3 body lines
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

## v2-signature-06 (signature)

The method that retrieves a value from a session-scoped store currently accepts a string identifier as a positional argument. Change this so the identifier must be passed as a keyword argument. Update all places where this method is called to use keyword-style passing for this identifier. Ensure that all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-signature-07 (signature)

Currently, when sending a message to the client, the type of message is passed as a regular argument. I need this argument to become keyword-only, meaning it must be specified by name when calling the function. Update all places where this message type is passed to ensure it's done using the keyword argument syntax. All existing tests should continue to pass after this change.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-08 (signature)

There is a method that stores data associated with a session. Currently, when calling this method to store data, you provide the data as a regular argument. I need to change this so that the data must be passed using a keyword argument. This means you must specify the argument's name when calling the method. Update all places where this method is called to use the keyword argument, ensuring all tests continue to pass. The data being stored is referred to as value.

- flag: signature: the parameter name stays in the request
- attempts: 2

## v2-signature-10 (signature)

There is a function that takes a list of content and a boolean flag to automatically detect images. Currently, the flag can be passed as a regular argument. I need to change this so the flag must be passed by name. Update all places where this function is called to use the named argument, ensuring all tests continue to pass. The default value of the flag should remain unchanged.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-11 (signature)

There is a function that creates a new model based on a provided Pydantic model. Currently, the Pydantic model is passed as the first argument to this function. I need to change this so that the Pydantic model must be passed using a keyword argument. Update all places where this function is called to use the keyword argument instead of passing it positionally. Ensure all tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-13 (signature)

Currently, when reporting an issue, the code accepts the description of the problem as a regular, positional argument. I need to change this so that the description must be passed using a keyword, specifically by writing description equals some value. This change needs to be applied everywhere in the project and its tests where this description is provided. All existing tests should continue to pass after this modification.

- flag: reveals the target: the requested name `error` contains it; the task needs a neutral new name or destination (re-derive and re-gate)
- flag: signature: the parameter name stays in the request
- attempts: 2

## v2-signature-14 (signature)

There's a function that validates a JSON schema. Currently, you can pass the schema to be validated either as the first positional argument, or by naming the argument. I need to change this so the schema must *always* be passed by name. Update all places where this function is called to use the named argument, ensuring all tests continue to pass. The schema argument is still required.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## v2-signature-15 (signature)

A method that searches a tree for nodes currently accepts a filter condition as either a positional or keyword argument. I need to modify this so the filter condition must always be passed using its name. Update all call sites of this method to use the named argument, ensuring all tests continue to pass. The filter condition itself remains required, and its type is unchanged.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## v2-signature-16 (signature)

The function that creates a string from a mapping or iterable currently accepts its input as a positional argument. Change this so that the input must be passed as a keyword argument. Update all places where this function is called to use the keyword argument instead of a positional one. The overall behaviour of the function and the application should remain the same, and all tests should continue to pass after the change.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-17 (signature)

The code takes a string and parses it into a dictionary, splitting key-value pairs. Currently, the input string is passed as a positional argument. Change this so the input string must be passed as a keyword argument. Update all places where this function is called to use the keyword argument instead of a positional one, ensuring all tests continue to pass after the change.

- flag: signature: the parameter name stays in the request
- attempts: 1

## v2-signature-18 (signature)

There is a function that checks if a hostname is trusted, and it accepts an optional list of domains to consider trusted. Currently, this list can be provided either as a positional or keyword argument. I need to enforce that this list must always be passed as a keyword argument. This requires updating all call sites to use the keyword argument syntax. Ensure all existing tests continue to pass after this change.

- flag: signature: the parameter name stays in the request
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
