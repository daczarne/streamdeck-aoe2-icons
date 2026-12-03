# Markdown style guide

- [Conventions](#conventions)
- [Running Markdown lint locally](#running-markdown-lint-locally)

Most of our Markdown style is enforced by [markdownlint][markdown-lint-repo], from `.markdownlint.yaml` and `.markdownlint-cli2.yaml` at the root of the repository, which this guide doesn't repeat. It covers only the conventions markdownlint doesn't check, or checks only in part.

## Conventions

- Text is not hard-wrapped. Each paragraph, list item or callout is written on a single line, however long, and the editor wraps it on screen. A line break inside a paragraph changes nothing in the rendered document, but it has to be moved every time the text is edited, and it makes diffs show whole paragraphs as changed. Code blocks and tables are not affected.
- Headings are at most 80 characters, counting the `#` markers. No linter checks it (`MD013` can't limit headings without also limiting text), so `/lint` does.
- A document with several sections starts with its H1, followed by a table of contents.
- Links are written in reference style, with the definitions collected at the bottom of the document.
- Unordered lists use `-`, indented by 2 spaces when nested.
- Proper names follow the capitalization enforced by `MD044` (for example GitHub and Python).
- Callouts use GitHub alerts (`> [!TIP]`, `> [!WARNING]`).

## Running Markdown lint locally

```shell
markdownlint-cli2 --config ".markdownlint.yaml" .
git grep -n -P '^(?=.{81})#{1,6} ' -- '*.md'   # headings over 80 characters
```

**Reference documents**:

- [Markdown lint][markdown-lint-repo]
- [Markdown lint CLI][markdown-lint-cli-repo]
- [Markdown lint action][markdown-lint-action-repo]

[markdown-lint-action-repo]: https://github.com/DavidAnson/markdownlint-cli2-action
[markdown-lint-cli-repo]: https://github.com/DavidAnson/markdownlint-cli2
[markdown-lint-repo]: https://github.com/DavidAnson/markdownlint
