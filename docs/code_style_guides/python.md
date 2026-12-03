# Python code style guide

- [Line length](#line-length)
- [Hanging parentheses](#hanging-parentheses)
- [Spaces around `=` in function arguments](#spaces-around--in-function-arguments)
- [Explicit keyword arguments](#explicit-keyword-arguments)
- [Type Hints](#type-hints)
- [Docstrings](#docstrings)
- [Comments](#comments)
- [Running Ruff and ty locally](#running-ruff-and-ty-locally)

This project follows [PEP 8][pep8] as its baseline, with the deviations described below. When in doubt, PEP 8 is the authority unless it conflicts with one of these rules.

Ruff enforces some of this automatically - see `pyproject.toml` for the full configuration. Ruff rules that directly contradict these style guide rules are disabled. Furthermore, the Ruff formatter is disabled because it does not allow configuring most of the changes explained here.

## Line length

We use a maximum line length of **120 characters** instead of PEP 8's 79. This applies to both code and docstrings. The wider limit reduces artificial line breaks in function signatures, conditionals, and string literals while still fitting comfortably on most modern screens.

## Hanging parentheses

When a statement doesn't fit on a single line, we break it using hanging parentheses. The closing parenthesis sits on its own line, aligned with the indentation level of the line that opened it:

```python
result = some_function(
    first_argument,
    second_argument,
    third_argument,
)
```

This applies to function definitions, function calls, collections, and any other construct that uses parentheses, brackets, or braces.

## Spaces around `=` in function arguments

Unlike PEP 8, we **add spaces** around the `=` sign in keyword arguments and default parameter values:

```python
# Yes
def create_user(name: str, active: bool = True) -> User:
    ...

user = create_user(name = "John", active = False)

# No
def create_user(name: str, active: bool=True) -> User:
    ...

user = create_user(name="John", active=False)
```

This solves PEP8's inconsistent use of space around `=` signs.

## Explicit keyword arguments

We are explicit about argument names whenever possible. Positional-only calls are acceptable only when the function's signature genuinely demands it (e.g. some builtins or standard-library functions), but in our own code and in most third-party calls we spell out every keyword:

```python
# Yes
response = client.post(url = "/users", json = payload)

# No
response = client.post("/users", payload)
```

## Type Hints

We use type hints everywhere - function signatures, return types, and local variables - even when the type seems obvious. This helps readability, tooling, and keeps the codebase consistent:

```python
name: str = "John"
count: int = 0
enabled: bool = True
user: User = User(name = "John")
items: list[str] = []
```

## Docstrings

We follow the [Google docstring convention][google-docstring], with one twist: the opening triple quotes go on their own line, and the summary starts on the **second** line.

Additionally, we always leave an empty line between the closing `"""` and the start of the function's body.

```python
def deactivate_user(user_id: int) -> None:
    """
    Deactivate a user account by setting its status to inactive.

    This does not delete the user from the database. The user can be
    reactivated later by an admin.

    Args:
        user_id: The ID of the user to deactivate.

    Raises:
        ResourceNotFoundError: If no user with the given ID exists.
    """

    ...
```

## Comments

We use the [Better Comments][better-comments] extension to tell kinds of comments apart. A marker is written right after the `#`: `#*` for step and section headers, `#!` for warnings, and no marker for a comment that explains the code. Ruff's rules against a missing space after `#` (`E265`) and against a `#!` that isn't a shebang (`EXE001`, `EXE003`, `EXE005`) are ignored for that reason.

Comments explain intent and stay general: they don't repeat what the code states, such as which files, values or paths, which goes stale the moment the code changes.

## Running Ruff and ty locally

Ruff's docstring and annotation rules check that every module, class and function has a docstring, and that every parameter and result has a type hint. [ty][ty] checks that the hints are right. To run them locally use:

```shell
uv run ruff check .
uv run ty check
```

[better-comments]: https://github.com/aaron-bond/better-comments
[pep8]: https://peps.python.org/pep-0008/
[google-docstring]: https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings
[ty]: https://github.com/astral-sh/ty
