# Beacon

Beacon is a small programming language for Minecraft Java Edition datapacks,
and `beaconmc` is its compiler. You write functions, loops and `if`/`else` in
one readable language; the compiler turns them into `.mcfunction` files and
JSON.

**Status: early development.** The compiler builds functions and
`on load` / `on tick` blocks that contain raw commands, for Minecraft 1.21.1.
Variables, `if`, loops and the rest of the language are designed but not built
yet. Nothing is published to PyPI.

- The language: [docs/language.md](docs/language.md)
- What the built datapack looks like: [docs/output.md](docs/output.md)
- Example projects: [examples/](examples/README.md)
- The plan and task list: [PLAN.md](PLAN.md), [TASKS.md](TASKS.md)

## A first look

```
# src/main.bcon
on load {
    /tellraw @a {"text":"Hello from Beacon","color":"gold"}
}

void report() {
    /say This is the function hello:main/report
}
```

```toml
# beacon.toml
namespace = "hello"
description = "Hello from Beacon"
output = "build"
```

`beaconmc build` in that folder writes a datapack into `build/`.

## Development setup

Python 3.12 or newer is needed.

On Windows (PowerShell):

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
| `beaconmc build examples/hello` | builds an example into `examples/hello/build/` |

The same four checks run on GitHub Actions for Windows and Linux.

## Licence

MIT. See [LICENSE](LICENSE).
