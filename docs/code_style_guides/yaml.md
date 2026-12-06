# YAML style guide

Our YAML style is enforced automatically by [yamllint][yamllint]. Rather than duplicating its rules here, refer to the `.yamllint.yaml` file at the root of the repository for the full configuration. As long as yamllint passes, the file is considered well-formatted.

## Running YAMLlint locally

To run YAMLlint locally use:

```shell
uv run yamllint -c .yamllint.yaml .
```

[yamllint]: https://github.com/adrienverge/yamllint
