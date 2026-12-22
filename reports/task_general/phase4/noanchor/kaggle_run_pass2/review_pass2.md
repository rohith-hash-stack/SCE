# No-anchor prompts: Pass 2

10 of 53 target tasks rewritten (7 accepted), relaxed scrubber (class names banned only as written), at most 3 tries.

## bd-signature-05 (signature) - REJECTED

There's a function that identifies whether a type is a generic type. Right now, it accepts the type being checked as its first argument, and you can provide it either by position or by explicitly naming the parameter. I need to change it so that the type must *always* be provided by explicitly naming the parameter 'type'. This means updating every call to this function across the codebase and tests. A user should receive an error if they try to pass the type without using 'type='.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request
- violation: names the target `is_generic`

## bd-signature-06 (signature) - REJECTED

There's a function that identifies collection types. Right now, it accepts the item to check as a regular argument. I want to modify it so that the item *must* be passed using a keyword. This means all calls to this function need to be updated to explicitly name the item being checked. The function's behavior should remain unchanged, and all existing tests should still succeed. The item being checked is still a required input.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- flag: signature: the parameter name stays in the request
- violation: names the target `is_collection`

## p3-hidden-09-na (rename_hidden) - REJECTED

The core component responsible for processing user requests and generating responses is being updated with a new internal name. Currently, the system uses one term to identify this component, but it should be consistently referred to as `Conduit` from now on. This requires updating all internal references to this component – wherever it’s called upon or its results are used, including the automated tests that verify its functionality. A user interacting with the system should experience no change in behavior; the system should continue to respond to their requests as expected.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected
- violation: names a function that must change: `name`
- violation: backticks

## bd-delete-03 (delete)

Within a server context, there's a way to access details about the current interaction. Currently, if you try to use this context information when no interaction is actively happening, an error message appears to the user. I need to remove the ability to access this interaction detail entirely, but all server functionality and tests must continue to work as before. The tests might need to be updated to not expect this information to be available.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bd-move-03-na (move)

A calculation determines a numerical representation of a date's position within the week. Currently, this calculation resides in a general utility module. I need to move this calculation into a new, dedicated module for similar operations. After the move, all uses of the calculation – including tests, other modules, and any string-based references – must be updated to reflect the new module location. The original module should no longer define or re-export this calculation, but may import it from the new module if it still needs it. Users expect date-related operations to continue functioning correctly after this change.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- scrubber warning: partial_hint: a gold module stem or half a gold name's words

## bd-move-08-na (move)

When defining a new database table, a specific operation prevents the creation of columns that enforce data distinctness. This operation is currently located with other database schema modification tools. I need to move this operation to a new file intended for operations that have been reorganized. After moving it, update all places where this operation is used – including within tests, other modules, and string literals – to import it from the new file. The original file should no longer contain or re-export this operation, but may import it if it still needs to use it. All tests must continue to pass after this change.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## bf-litestar-686d14fc (bugfix)

When a parameter is defined for all routes, and no data type is specified for it, the application doesn't enforce any rules about the parameter's value. A user expects that if they define a rule for a parameter that applies to all routes, the application will check that the rule is valid and raise an error if it isn't. Instead, the application accepts the configuration without complaint, and the rule is never enforced. I want the application to reject configurations where a parameter applying to all routes has no data type defined.

- tries: 3; banned-word hint shown: True; reason: pass 1 rejected

## bf-pendulum-24ff0e58 (bugfix)

A user trying to determine a date within a period – like a month, quarter, or year – that corresponds to a particular day of the week is getting results that vary depending on their system’s calendar configuration. For example, a date calculated as being on a certain weekday in one month might be different when viewed in another month, even if the settings within the application haven't changed. The user expects to consistently get the correct date for a given weekday within a period, independent of their system’s calendar settings, with the week always starting on a Monday.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected
- flag: multi-site fix: 4 functions

## bf-werkzeug-eef696b1 (bugfix)

When a user sends data intended as JSON in a request, but doesn't indicate this with the correct information in the request headers, they currently receive a general error message saying something went wrong with the request. Instead, the user should receive a more specific error message explaining that the format of the data sent is not supported. They expect a clear indication that the data needs to be sent in a different format.

- tries: 2; banned-word hint shown: True; reason: pass 1 rejected

## p3-hidden-10-na (rename_hidden)

There is a data container class used for event data. It's currently named in a way that conflicts with other things in the project. I need to rename this data container class to something else, specifically to 'Conduit'. This change needs to be applied everywhere in the project where this container is used – in function calls, variable assignments, and within tests. It's important that all references are updated to the new name, and no old references remain. The tests should continue to pass after this change.

- tries: 1; banned-word hint shown: False; reason: pass 1 rejected
- flag: little to describe: no docstring and at most 3 body lines
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
