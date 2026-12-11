# Contributing to Beacon

Thank you for looking. Beacon is young, and help is welcome as issues and
as pull requests.

## What helps most

- **Report something that went wrong.** A build that fails when it should not,
  a pack that does the wrong thing in the game, or a message that did not help
  you fix the problem. A confusing message counts as a bug.
- **Tell us what you tried to write and could not.** A real datapack task that
  is awkward or impossible in Beacon is the most useful thing for deciding
  what comes next.
- **Discuss the language.** Ideas for syntax and features are welcome as
  issues. `PLAN.md` lists what is decided and what is planned, so check there
  first.

## Reporting a bug

[Open an issue](https://github.com/Omlettuce/Beacon/issues/new/choose) and
include:

1. The smallest `.bcon` source that shows the problem, and your `beacon.toml`.
2. What you expected, and what happened instead. For a build error, paste the
   whole message. For a pack that misbehaves in the game, say what you did in
   the game and paste the generated `.mcfunction` file if you can find it.
3. The output of `beaconmc --version`, your Minecraft version, and your
   operating system.

Beacon reads raw commands (lines that start with `/`) against Minecraft's
list of commands, and writes them into the pack as they are. A command that
the build refuses and Minecraft accepts is a bug, and so is one that Beacon
changed on the way. A command that builds and Minecraft rejects is worth
reporting too: the check can then learn it.

## Suggesting a change to the language

Describe the datapack you are trying to make before the syntax you would like.
Show the `.mcfunction` commands you would write by hand today, and then how
you would like to write it in Beacon. A suggestion that comes with a real use
is much easier to decide on.

## Pull requests

Pull requests are open since version 0.1 was published.

- **A fix can come straight as a pull request**: a bug in the compiler, a
  message that could be clearer, a missing test, a mistake in the
  documentation.
- **A change to the language needs an issue first.** New syntax, a new
  feature, or a change to what a program builds follows from a decision
  about the language, and that decision is made before the code is written.
  A pull request that brings its own syntax without one will be pointed
  back to an issue, however good it is.
- **The four checks below have to pass**, and a change someone using Beacon
  would notice gets a line in `CHANGELOG.md` under "Unreleased". A new
  feature or message gets a test, as every one so far has.

## Working on the code yourself

The licence is MIT. `PLAN.md` describes how the compiler is put together.

Python 3.12 or newer is needed. On Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

On Linux or macOS:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Then, with the environment active:

| Command | What it does |
|---|---|
| `pytest` | runs the tests |
| `ruff check .` | lints |
| `ruff format .` | formats the code |
| `pyright` | type checks in strict mode |
| `beaconmc build examples/hello` | builds an example into `examples/hello/build/hello/` |

The same four checks run on GitHub Actions for Windows and Linux.

The tests build every example in `README.md` and `docs/`, and compare what a
page says an example builds with what the compiler builds.
`tests/test_docs.py` explains how a page marks its examples.

The Visual Studio Code extension in `editors/vscode/` has tests of its own,
which need Node.js: `npm install` and then `npm test` in that folder. They
cover the colours and the code that starts the language server. The
language server itself is part of the compiler: `src/beaconmc/lsp.py` reads
and writes the messages, `src/beaconmc/server.py` answers them, and
`tests/test_lsp.py` and `tests/test_server.py` test them. No test starts
Visual Studio Code, so after a change to either side, try it in the editor:
the extension's page says how.

The list of commands of a Minecraft version is the file
`src/beaconmc/targets/<version>.commands.json`. It is not written by hand:
`python scripts/refresh_targets.py 1.21.1` downloads it again from
[misode/mcmeta](https://github.com/misode/mcmeta), which publishes what the
game's own data generator writes, and compares the pack format there with
the one in `<version>.toml`.
