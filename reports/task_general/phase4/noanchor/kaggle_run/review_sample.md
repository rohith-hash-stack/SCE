# No-anchor prompts: review sample

25 of 104 accepted prompts (157 generated, 53 rejected by the scrubber), drawn with seed 907.

## bd-delete-05 (delete)

There is a function that attempts to convert a version string into a structured version object. If the input is already a structured version, it's returned as is. If the input is a string, it tries to parse it; if parsing fails, it returns nothing. Remove this function, ensuring that all existing tests continue to pass after the removal. It seems like other parts of the code might be calling this function to ensure version compatibility.

- flag: homonyms: `_coerce_version` is defined more than once in the repository
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-delete-06 (delete)

The web server framework currently extracts path information from the WSGI environment and returns it as a string. This extraction is done by a dedicated function. I'd like to remove this function. The framework should still be able to handle requests correctly after this removal, and all existing tests should continue to pass without modification. It seems like this functionality might be handled elsewhere, or is no longer needed.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bd-delete-08 (delete)

The application has a component that figures out how the Python script was initially launched, including the executable and any arguments. This information is then used to recreate the launch conditions for restarting the process. Remove this component. The application should still be able to restart correctly without it, and all existing tests must continue to pass after the removal. It handles cases where the script is run directly, or as a module.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bd-move-07-na (move)

There's a function that generates unique names with a given prefix. Currently, it's defined in a general utility module. I need to move this function into a new dedicated module for related operations. After moving it, update all places where this function is used – including in other modules, tests, string literals, and type stubs – to import it from the new module. The original utility module should no longer define or re-export this function, but may import it from the new module if it still needs to use it. All tests should continue to pass after this change.

- attempts: 1

## bd-signature-01 (signature)

The code currently accepts a data item as a positional argument when adding a new part to a multipart message. Change this so that the data item must be passed using its name. Update all places where this data item is passed to reflect this change, ensuring that existing tests continue to pass after the modification. This will enforce a more explicit way of providing the data item.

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

## bf-arrow-016fb9eb (bugfix)

When displaying dates and times in Farsi, the application currently shows month and weekday names in English. Users expect to see these names localized to Farsi, so that the entire date and time is displayed in their language. This applies to both the full names and the abbreviated names of months and weekdays.

- attempts: 1

## bf-arrow-403c29fd (bugfix)

The application sometimes returns an incorrect time when shifting dates and times, specifically around daylight saving time transitions. For example, shifting a time forward by one hour near the spring forward transition results in the wrong hour being calculated. I expect the time to be correctly adjusted, accounting for daylight saving time. The application should handle these transitions properly and return the expected time.

- flag: multi-site fix: 4 functions
- attempts: 1

## bf-cattrs-304e3700 (bugfix)

When converting a dictionary to a named tuple using the conversion library, a user can enable detailed validation to get more specific error messages. Currently, if the user enables detailed validation when creating the structure hook for named tuples, it is silently ignored. The user expects that when detailed validation is enabled, any errors during the conversion process will be wrapped in a specific validation error, providing more context about what went wrong.

- attempts: 1

## bf-cattrs-f4a73850 (bugfix)

When converting to a typed dictionary, if the input is not a dictionary, the user sees a generic error message saying 'expected a mapping'. Instead, the user should see a more specific error message indicating the invalid type of the input, for example, 'expected a mapping, not int' or 'expected a mapping, not list'. This applies when the input is something other than a dictionary.

- attempts: 1

## bf-fastmcp-3f966278 (bugfix)

Currently, when a user attempts to use an unregistered client, they receive an error page. This page displays a helpful message, but it doesn't include the important endpoints needed to register the client or find the authorization server metadata. The user expects to see these endpoints displayed on the error page, similar to how they are provided in the JSON response for API clients. The endpoints should be displayed in a way that prevents cross-site scripting attacks.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-fastmcp-c53e9a85 (bugfix)

Applications registered using a client-controlled document are sometimes granted broader permissions than the server administrator intends. Currently, requested scopes in the document are passed directly to the authorization server, even if those scopes are not permitted by the server’s configuration. The user expects that the server will enforce a list of allowed scopes, and only grant permissions within that list. The component responsible for handling these documents should check requested scopes against a server-defined allowlist, and only forward the overlapping scopes. If no requested scopes are allowed, the authorization process should fail. A new configuration option has been added to control the allowed scopes, and a function added to enforce this restriction.

- flag: multi-site fix: 6 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-instructor-0e885f2b (bugfix)

The system tries to find quotes within a larger text. Currently, even very short quotes are sometimes incorrectly matched to unrelated parts of the text if the 'fuzziness' setting is high enough. For example, the quote 'dog' might be found within the text 'The cat sleeps.'. I need the system to be more strict about matching short quotes, so that it only finds them when they are a very close match to the source text. Also, if either the quote or the source text is empty, no matches should be found.

- attempts: 1

## bf-instructor-3d6ff42b (bugfix)

The system attempts to load data from a cache. Sometimes the cached data is in an older format where the entire cached value is treated as the model, and sometimes it's a dictionary with 'model' and 'raw' keys. Currently, if the cached data is a dictionary and contains a key named 'model' with a string value, the system always tries to interpret that string as a JSON document representing the model, even if that string is invalid or doesn't match the expected model structure. This causes issues when the cached data contains a legitimate object with a field also named 'model'. I need the system to first check if the 'model' value is a valid JSON string that can be parsed into the expected model. If parsing fails, or if the cached data isn't a dictionary with 'model' and 'raw' keys, it should fall back to treating the entire cached value as the model.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-instructor-faa7fbb1 (bugfix)

When processing a stream of responses from the Anthropic provider, if the stream ends with a message indicating it stopped due to reaching the maximum number of tokens, the user currently receives a silently truncated list of results. Instead, the user should receive an error indicating that the output was incomplete. This should only happen when the stream is expected to be a complete list of items, not just a single result.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-pendulum-c8068a79 (bugfix)

Currently, when a time period is copied using a standard copy mechanism, the copy and the original share the same internal start and end points. This means modifying the start or end of the copy also changes the original, which is unexpected. I need the copy operation to create a completely independent time period, so changes to the copy do not affect the original, and vice versa.

- attempts: 1

## bf-pydantic-ai-7d718110 (bugfix)

When a conversation is resumed after being paused, any messages added by a 'before model request' hook are incorrectly included as part of the original, paused request's history. This causes the resumed request to start with an incorrect context. I need the system to correctly identify the boundary between the original request and any messages added by hooks during resumption, so that the resumed request's history only includes messages from before the pause.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1

## bf-pydantic-b0cd9d34 (bugfix)

When generating a JSON schema from a Pydantic model that includes standard library dataclasses or typed dictionaries, configuration settings from the parent model, like string length restrictions, were not always being applied to the schema for those nested types. A user would see that these nested types did not have the expected validation rules in their schema. I need the schema generation to propagate these configuration settings to the nested dataclasses and typed dictionaries unless those nested types define their own configuration.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-scrapy-0778a741 (bugfix)

Currently, when a redirect target URL contains only a fragment identifier or a URL-encoded version of a hash symbol, the system incorrectly appends the original request's fragment to the redirected URL. This results in a final URL that includes both fragments, which is not the intended behavior. I need the system to preserve the fragment in the redirect target if it exists, or to correctly handle encoded hash symbols, without adding the original fragment.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-scrapy-54da6c88 (bugfix)

The documentation states that a response status code of 999 indicates throttling, and suggests adjusting the download speed or using download slots to resolve it. However, the documentation also describes an older way to control how many requests happen at once, which is now discouraged in favor of a different setting. When a spider uses the older setting, a warning message appears, but it's still used instead of the new setting. I've noticed that the documentation for download slots now refers to a specific configuration setting directly, rather than relying on a value defined within the spider itself. I'm seeing that a value defined within the spider to control download speed is no longer respected when using the configuration setting for download slots. I expect the documentation to accurately reflect the current behaviour, and that the spider's speed setting is not used when the configuration setting is active.

- flag: multi-site fix: 11 functions
- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-sqlglot-c32d7e36 (bugfix)

Users are encountering an error when trying to use the term 'current_path' in their SQL queries. The system does not recognize it as a valid identifier or function. They expect to be able to select the current path as a column, and to use it in a query without syntax errors. The system should treat 'current_path' as a valid expression, similar to how it handles other built-in functions.

- scrubber warning: code-like token `current_path` (not a repository name)
- attempts: 1

## bf-sqlglot-ebe4585a (bugfix)

When a query includes a sequence of operations that expands an array into rows and calculates an index for each row, the resulting Trino SQL sometimes produces incorrect index values, or fails to generate valid SQL. A user expects the index to accurately reflect the position of each element within the original array, starting from zero. This issue appears when the array expansion is combined with other operations, like joining the result with another table, and when filtering based on the calculated index. The generated SQL doesn't consistently produce the expected zero-based index.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## bf-sqlglot-fb46cd78 (bugfix)

The system currently struggles to correctly translate date part extractions, like year, month, and day, from a query into equivalent SQLite. When a user requests these parts, the system produces incorrect SQL that doesn't return the expected integer or floating-point values. I need the system to accurately generate SQLite code for extracting date parts, ensuring the results match those from other database systems, and that the data types are handled correctly, especially when dividing to calculate things like the quarter.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 2

## p3-hidden-12-na (rename_hidden)

There is an error class used to signal problems with the response payload from a server. This class is currently named in a way that doesn't clearly reflect its purpose within the system. I need to rename this error class to something more descriptive, specifically to 'Conduit'. Please update all instances where this error class is used – in function calls, variable assignments, and within tests – to reflect the new name. Ensure that the tests continue to pass after this change. It's important to only rename this specific error class and not others with similar names.

- scrubber warning: partial_hint: a gold module stem or half a gold name's words
- attempts: 1
