# No-anchor prompts: flagged and rejected

10 tasks: every rejection, every writer-ambiguous answer, and every mechanical flag (multi-site fix, signature, homonyms, little to describe, reveals the target).

## bd-move-03-na (move) - REJECTED

A function that determines the day of the week from a date is currently located in a utility module. I need to move this function to a new module specifically for date-related operations. Following the move, all uses of this function throughout the codebase – including tests, other modules, and string literals – must be updated to reflect the new module location. The original utility module should no longer define or re-export this function, but may import it from the new module if needed.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- violation: names the target `week_day` (every word of it)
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
