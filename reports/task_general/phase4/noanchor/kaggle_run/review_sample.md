# No-anchor prompts: review sample

15 of 15 accepted prompts (20 generated, 5 rejected by the scrubber), drawn with seed 907.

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

## bd-move-05-na (move)

A function that calculates a blended RGB color is currently defined in the color handling module. I need to move this function to a newly created module for relocated operations. After the move, update all uses of this function throughout the project – including tests, type stubs, and string-based code – to import it from the new module. The original module should no longer define or re-export this function, but may import it from the new module if it still needs to use it.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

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

## p3-hidden-11-na (rename_hidden)

There is a class that defines a table of routes for a web application. This class is used throughout the project to register routes using methods like adding routes for different request types. The name of this class needs to be changed to 'Conduit'. Please update all instances where the old name is used – in function calls, variable assignments, and within tests – to reflect the new name. This change should be comprehensive, covering all code, including template files, stub files, and strings. Ensure all tests continue to pass after this refactoring.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## p3-hidden-12-na (rename_hidden)

There is an error class used to signal problems with the response payload from a server. This class is currently named in a way that doesn't clearly reflect its purpose within the system. I need to rename this error class to something more descriptive, specifically to 'Conduit'. Please update all instances where this error class is used – in function calls, variable assignments, and within tests – to reflect the new name. Ensure that the tests continue to pass after this change. It's important to only rename this specific error class and not others with similar names.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## p3-hidden-14 (rename_hidden)

There is a function that converts Python objects into XML strings. This function is used in several places throughout the project, including in code, tests, and potentially within string literals or template files. I need to rename this function to render_as_xml and update all instances where the original name was used to reflect the change. Ensure that all calls, references, and test cases are updated to use the new name. The goal is to completely replace the old name with the new one, without leaving any aliases behind.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2
