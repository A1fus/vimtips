# vimtip

A small, dependency-free CLI that shows one built-in Vim or Neovim command each day. It reads the installed command indexes, combines equivalent help tags, and keeps a local history so tips do not repeat until the catalog has been exhausted.

## Requirements

- Python 3.12 or newer
- Vim and Neovim, both with their help documentation installed

The catalog is built from each editor's `doc/index.txt`. It includes Normal, Visual, Insert, and Ex commands; options, concepts, and plugin commands are excluded. The available tips reflect the versions installed on your machine.

## Install

```sh
uv tool install .
```

This installs the package in an isolated environment and exposes the `vimtip` command on your `PATH`. To build a wheel and source distribution, run:

```sh
uv build
```

The artifacts are written to `dist/`.

## Usage

```sh
vimtip
```

Run the displayed `:help` command in Vim or Neovim to read more. Use `vimtip --reset` to start a fresh rotation. From a source checkout, `python3 vimtip.py` also works.

```sh
vimtip --reset
```

By default, only commands with a key binding are shown, so `:`-commands such as `:write` are skipped. To include them, pass `--no-keybound-only`.

The setting can also be saved in the `VIMTIP_KEYBOUND_ONLY` environment variable. Accepted values are `1`/`0`, `on`/`off`, `true`/`false` and `yes`/`no`. The command-line flag takes precedence over the variable. An unset or blank variable uses the default.

```sh
export VIMTIP_KEYBOUND_ONLY=off   # include :-commands in every run
vimtip --keybound-only            # flag overrides the variable for this run
```

The state file is stored in `~/Library/Application Support/vimtip` on macOS, `%LOCALAPPDATA%/vimtip` on Windows, or `$XDG_STATE_HOME/vimtip` on Unix (defaulting to `~/.local/state/vimtip`). Repeated runs on the same local date show the same tip.

## Development Setup and Contributing

This project is managed with [uv](https://docs.astral.sh/uv/). From a checkout, create the virtual environment and install the project with its development dependencies:

```sh
uv sync
```

Run commands inside the environment with `uv run`, for example `uv run vimtip` or `uv run python vimtip.py`.

Before submitting a change, run the type check and tests:

```sh
uv run pyright
uv run pytest
```

Dependencies are recorded in `pyproject.toml` and locked in `uv.lock`. Commit the lockfile with any dependency change, and update it with `uv lock --upgrade-package <name>` or `uv add --dev <name>`.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## TODO List
- Send to slack
- Thumbs up/thumbs down: frequency sampler
  - See thumbs again more recently
