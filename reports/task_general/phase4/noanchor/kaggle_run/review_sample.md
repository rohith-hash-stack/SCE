# No-anchor prompts: review sample

25 of 30 accepted prompts (40 generated, 10 rejected by the scrubber), drawn with seed 907.

## bd-delete-04 (delete)

There is a function that checks if a given value is one of a predefined set of allowed values. If the value is not in the allowed set, it raises an error. This function is no longer needed. Please remove it from the codebase, ensuring that all existing tests continue to pass after the removal. I'm unsure if other parts of the code rely on this function's specific behaviour, so please be careful.

- attempts: 1

## bd-delete-06 (delete)

The web server framework currently extracts path information from the WSGI environment and returns it as a string. This extraction is done by a dedicated function. I'd like to remove this function. The framework should still be able to handle requests correctly after this removal, and all existing tests should continue to pass without modification. It seems like this functionality might be handled elsewhere, or is no longer needed.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-delete-08 (delete)

The application has a component that figures out how the Python script was initially launched, including the executable and any arguments. This information is then used to recreate the launch conditions for restarting the process. Remove this component. The application should still be able to restart correctly without it, and all existing tests must continue to pass after the removal. It handles cases where the script is run directly, or as a module.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bd-delete-10 (delete)

There is a utility function that takes a datetime object and returns its ISO8601 string representation. This function is no longer needed. Remove it from the codebase, ensuring that all existing tests continue to pass after the removal. I need help identifying where this function is used so I can update the calling code if necessary, but I don't know what the calling code is.

- flag: writer: ambiguous (I don't know where the function is called, so I cannot describe the change without naming it.)
- scrubber warning: code-like token `ISO8601` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-move-01-na (move)

There is a function that raises an exception when an unsupported type is encountered during data structure conversion. This function is currently defined in a file alongside other utility functions. I need to move this function into a new, dedicated file. After moving it, update all places where this function is used – including in tests, type stubs, and any string literals containing code – to import it from the new file. The original file should no longer define or re-export this function, but may import it if it still needs to call it.

- attempts: 1

## bd-move-02-na (move)

There is a function that checks if a given type is a named tuple. This function is currently defined in a module dealing with collections. I need to move this function into a new module dedicated to operations that have been relocated. After moving it, I need to update all places where this function is used – including in other modules, tests, and any string literals or type stubs – to import it from the new module. The original module should no longer define or re-export this function, but may import it from the new module if needed.

- attempts: 1

## bd-move-04-na (move)

There is a function that converts a Unix timestamp to a broken-down time tuple. This function is currently located in a module containing helper functions. Move this function to a new module dedicated to shared operations. After moving it, update all instances where this function is used throughout the codebase – including tests, type stubs, and any places where the function is referenced within strings – to import it from the new module. Ensure the original module no longer defines or re-exports this function, but may import it if it still needs to use it. All tests should continue to pass after this change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-move-06-na (move)

There is a utility function that accepts a variable number of boolean or potentially missing values and returns the first present boolean, or the last value if all inputs are missing. This function is currently defined in a file alongside other related utilities. I need to move this specific function into a new, dedicated file. After moving it, I need to update all places where this function is used – including in tests, other modules, and any string-based code – to import it from the new file. The original file should no longer define or expose this function, but may import it from the new location if needed.

- attempts: 2

## bd-move-07-na (move)

There's a function that generates unique names with a given prefix. Currently, it's defined in a general utility module. I need to move this function into a new dedicated module for related operations. After moving it, update all places where this function is used – including in other modules, tests, string literals, and type stubs – to import it from the new module. The original utility module should no longer define or re-export this function, but may import it from the new module if it still needs to use it. All tests should continue to pass after this change.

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

## bf-cattrs-354a1419 (bugfix)

Currently, when a user attempts to serialize a data structure containing a deque, the process fails. The user expects to be able to serialize and deserialize data structures that include deques without errors. The application should convert deques into lists before passing them to the underlying serialization library, ensuring that deques, even when nested within other structures like classes or data classes, are handled correctly during serialization.

- attempts: 1

## bf-instructor-faa7fbb1 (bugfix)

When processing a stream of responses from the Anthropic provider, if the stream ends with a message indicating it stopped due to reaching the maximum number of tokens, the user currently receives a silently truncated list of results. Instead, the user should receive an error indicating that the output was incomplete. This should only happen when the stream is expected to be a complete list of items, not just a single result.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-marshmallow-b4bdecd4 (bugfix)

Currently, when a user provides a boolean value to a field that expects a time duration, the system throws a generic error message saying the input is not a valid period of time. Similarly, very large numbers are also flagged with the same generic error. I need the system to provide more specific error messages: a message indicating the input is invalid when a boolean is provided, and a message indicating the number is too large when a very large number is provided. The user should understand the specific reason for the error.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-packaging-cf2cdf09 (bugfix)

The system generates tags describing the Python interpreter. Currently, if the interpreter's ABI includes 't', indicating a threaded build, the generated tags do not always include 'abi3t' when they should. A user expects that when a threaded CPython interpreter is detected, tags with 'abi3t' are included in the generated list, alongside other relevant tags. The system needs to correctly identify threaded builds and generate the appropriate tags.

- scrubber warning: code-like token `abi3t` (not a repository name)
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-pydantic-ai-7d718110 (bugfix)

When a conversation is resumed after being paused, any messages added by a 'before model request' hook are incorrectly included as part of the original, paused request's history. This causes the resumed request to start with an incorrect context. I need the system to correctly identify the boundary between the original request and any messages added by hooks during resumption, so that the resumed request's history only includes messages from before the pause.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-sqlglot-c891883e (bugfix)

I am seeing issues with how the SQL parser handles dollar-quoted strings, also known as heredoc strings. Currently, the parser is too restrictive about what characters are allowed in the tag portion of the string. For example, a string like $1aSELECT x + 1$1a is not being parsed correctly, and is instead being split into multiple tokens. I expect the parser to correctly identify the entire string as a single heredoc string, even if the tag contains alphanumeric characters. The parser should also correctly handle cases where the tag starts with a digit.

- flag: multi-site fix: 4 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## p3-hidden-05-na (rename_hidden)

There is a base class used for transforming sequences of different types of objects, and for looking up individual objects. This class is used throughout the project. The name of this class should be changed to Conduit. All instances of the old name in the code, including in tests, templates, and stub files, must be updated to use the new name. The functionality of the class and its methods should remain unchanged, and all tests must continue to pass after the change.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## p3-hidden-07-na (rename_hidden)

There is a component that defines how a spider follows links and processes requests. Currently, this component is identified by a specific name. I need to rename this component to 'Conduit' throughout the entire project. This includes all places where it's created, used as a parameter, referenced within functions, and tested. Ensure that all tests continue to pass after this change. The renaming should be comprehensive, covering any occurrences within the code, including strings and template files. There are other similarly named components elsewhere in the project; those should remain untouched.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## p3-hidden-08 (rename_hidden)

The application currently has a function that takes a raw language model response and transforms it into a structured format. This function is used throughout the codebase and in tests. I need this function to be renamed to reflect a change in its role. Please rename all instances of this function, including calls, references, and test cases, ensuring that the application continues to function correctly after the change. The renaming should be comprehensive, covering all occurrences within the project, including templates, stub files, and code within strings. The old function name should not be retained as an alias.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## p3-hidden-12-na (rename_hidden)

There is an error class used to signal problems with the response payload from a server. This class is currently named in a way that doesn't clearly reflect its purpose within the system. I need to rename this error class to something more descriptive, specifically to 'Conduit'. Please update all instances where this error class is used – in function calls, variable assignments, and within tests – to reflect the new name. Ensure that the tests continue to pass after this change. It's important to only rename this specific error class and not others with similar names.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## p3-hidden-14 (rename_hidden)

There is a function that converts Python objects into XML strings. This function is used in several places throughout the project, including in code, tests, and potentially within string literals or template files. I need to rename this function to render_as_xml and update all instances where the original name was used to reflect the change. Ensure that all calls, references, and test cases are updated to use the new name. The goal is to completely replace the old name with the new one, without leaving any aliases behind.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
