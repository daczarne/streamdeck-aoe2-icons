# Markdown style guide

Our Markdown style is enforced automatically by [markdownlint][markdown-lint-repo]. Rather than duplicating its rules
here, refer to the `.markdownlint.yaml` file at the root of the repository for the full configuration. As long as
markdownlint passes, the file is considered well-formatted.

## Running Markdown lint locally

To run `markdownlint` locally use:

```shell
markdownlint-cli2 --config ".markdownlint.yaml" "**/*.md"
```

Beware of local untracked files that may cause this to fail. If they are inside py-cached folders, these can usually
be removed safely.

**Reference documents**:

- [Markdown lint][markdown-lint-repo]
- [Markdown lint CLI][markdown-lint-cli-repo]
- [Markdown lint action][markdown-lint-action-repo]

[markdown-lint-action-repo]: https://github.com/DavidAnson/markdownlint-cli2-action
[markdown-lint-cli-repo]: https://github.com/DavidAnson/markdownlint-cli2
[markdown-lint-repo]: https://github.com/DavidAnson/markdownlint
