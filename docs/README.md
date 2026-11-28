# Setting up the local environment

This guide explains how to setup the basic local environment that comes with this repository. For more specialized use
cases, update and modify as needed.

## Creating a new environment with `uv`

The environment includes the following dev libraries:

- [`ruff`][ruff-repo]
- [`YAMLlint`][yamllint-repo]
- [`pytest`][pytest-repo]

To create a new environment using the `uv.lock` run the following commands:

```shell
uv sync --locked --all-extras --dev
```

Because of how `uv` works, just running `uv sync` will take care of creating a virtual env (if none exists) and
installing all dependencies in the environment, including the dev ones.

If you still want to activate the environment use:

```shell
source .venv/bin/activate
```

You can verify that the environment was correctly created by running:

```shell
$ uv tree
Resolved 10 packages in 4ms
python-projects v0.1.0
├── pytest v8.3.5 (group: dev)
│   ├── iniconfig v2.1.0
│   ├── packaging v25.0
│   └── pluggy v1.6.0
├── ruff v0.15.0 (group: dev)
└── yamllint v1.37.1 (group: dev)
    ├── pathspec v0.12.1
    └── pyyaml v6.0.2
```

The output of the `uv tree` command might look slightly different in the future, but the main packages should be there.

## Set the correct interpreter

Once the environment has been setup, make sure to update the path to the correct Python interpreter in
`.vscode/settings.json`. This should happen automatically.

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/.venv/bin/python",
}
```

This will ensure that when VS Code is launched the correct environment will be automatically loaded.

## Running CSpell locally

To run CSpell locally use:

```shell
cspell lint --config ".cspell.json" --dot .
```

**Reference documents**:

- [CSpell][cspell-repo]
- [CSpell CLI][cspell-cli-repo]

[cspell-cli-repo]: https://github.com/streetsidesoftware/cspell/tree/main/packages/cspell
[cspell-repo]: https://github.com/streetsidesoftware/cspell/tree/main
[pytest-repo]: https://github.com/pytest-dev/pytest
[yamllint-repo]: https://github.com/adrienverge/yamllint
[ruff-repo]: https://github.com/astral-sh/ruff
