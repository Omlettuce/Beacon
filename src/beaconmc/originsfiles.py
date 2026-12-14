"""The files the blocks of the Origins module become.

A `power` block becomes one JSON file: a `multiple` power with a sub-power
for each `on` block and for each sub-power written as JSON. Which type each
event builds is in the data of the Origins build, not here. An `origin` and
a `layer` block become a file each, and the layers that origins are
`choosable in` get the origin added to them, in a file of their own when
the layer is not a block of the pack.

A `resource` line becomes a `resource` power, and a `toggle` line a power
for its key and one that sets the value it starts at. At the top level of a
file each is a power of its own, which has no name to show, so it is hidden
on the screen where a player chooses an origin.
"""

from __future__ import annotations

import difflib
import json
from collections.abc import Callable
from typing import Any

from beaconmc import checked, floats
from beaconmc.diagnostics import Diagnostics
from beaconmc.naming import listed
from beaconmc.origins import (
    LIFE_SUB_POWERS,
    EventInfo,
    OriginsBuild,
    condition_words,
    toggle_names,
)
from beaconmc.source import Span
from beaconmc.syntax import Type

type _Place = tuple[int, Span | int, str]


class _Pieces:
    """Text put together piece by piece, with where each piece comes from in the source."""

    def __init__(self) -> None:
        self.text = ""
        self.places: list[_Place] = []

    def add(self, piece: str, origin: Span | int) -> None:
        self.places.append((len(self.text), origin, piece))
        self.text += piece

    def add_written(self, places: tuple[_Place, ...], dedent: int, indent: str, at: Span) -> None:
        """Text from the source, with the places it was read with.

        Each line after the first loses up to `dedent` of the spaces it starts
        with and gets `indent` in their place. That new start of a line is
        put down to `at`.
        """
        for _, origin, piece in places:
            if isinstance(origin, Span):
                self.add(piece, origin)
                continue
            for number, line in enumerate(piece.split("\n")):
                if number > 0:
                    spaces = len(line) - len(line.lstrip(" "))
                    kept = line[min(dedent, spaces) :]
                    origin += len(line) - len(kept)
                    self.add("\n" + indent, at)
                    line = kept
                if line:
                    self.add(line, origin)
                # `\${` in the source is `${` here, one character shorter. The
                # line end that follows is one more.
                origin += len(line) + line.count("${") + 1


def _slice(places: tuple[_Place, ...], start: int, end: int) -> tuple[_Place, ...]:
    """The places of the characters from `start` up to `end` of the text they were read with."""
    cut: list[_Place] = []
    for begins, origin, piece in places:
        low = max(start, begins)
        high = min(end, begins + len(piece))
        if low >= high:
            continue
        skipped = low - begins
        if isinstance(origin, int):
            # `\${` in the source is `${` in the text, one character shorter.
            origin += skipped + piece[:skipped].count("${")
        cut.append((low - start, origin, piece[skipped : high - begins]))
    return tuple(cut)


def _entry(
    out: _Pieces, item: checked.Field | checked.MoreFields, namespace: str, first: bool
) -> bool:
    """Write an entry of a file that a line of settings or `json { ... }` gives.

    `first` says whether nothing has been written inside the `{` yet. The
    result says the same after this entry.
    """
    match item:
        case checked.Field():
            out.add("\n  " if first else ",\n  ", item.span)
            out.add(f"{json.dumps(item.field)}: ", item.span)
            for piece, span in item.pieces:
                out.add(piece if isinstance(piece, str) else json.dumps(piece.id(namespace)), span)
            return False
        case checked.MoreFields():
            inner = _inner(item.text)
            if inner is None:
                return first
            start, end, dedent = inner
            out.add("\n  " if first else ",\n  ", item.span)
            out.add_written(_slice(item.places, start, end), dedent, "  ", item.span)
            return False


def _inner(text: str) -> tuple[int, int, int] | None:
    """Where the entries inside the `{ }` of JSON from the source start and end,
    and how far its lines after the first are indented. `None` when there are none."""
    start = text.index("{") + 1
    end = text.rindex("}")
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    if start == end:
        return None
    lines = text[start:end].split("\n")
    dedent = min(
        (len(line) - len(line.lstrip(" ")) for line in lines[1:] if line.strip()),
        default=0,
    )
    return start, end, dedent


def target_tag(namespace: str) -> str:
    """The tag the other entity has while the block of `on hit` runs."""
    return f"{namespace}.target"


def power_file(
    build: OriginsBuild,
    namespace: str,
    power: checked.Power,
    function_of: Callable[[checked.Unit, int], str],
    block_of: Callable[[checked.Unit], checked.Block | None],
    diagnostics: Diagnostics,
) -> checked.JsonFile:
    """The JSON file of a `power` block: a `multiple` power with a sub-power for
    each `on` block and each sub-power written as JSON.

    `function_of` gives the full name of the function an `on` block, or a
    test in its `when`, becomes, and with a number above 0 that of a run of
    its code after an action line (`checked.code_runs`). `block_of` gives
    the checked code of the block. A word of a `when` that is not a condition
    of the build is reported.
    """
    out = _Pieces()
    out.add(f'{{\n  "type": {json.dumps(build.type("multiple"))}', power.span)
    halves = {
        item.unit.life: function_of(item.unit, 0)
        for item in power.items
        if isinstance(item, checked.PowerEvent) and item.unit.life is not None
    }
    for item in power.items:
        match item:
            case checked.Field() | checked.MoreFields():
                _entry(out, item, namespace, first=False)
            case checked.PowerEvent() if item.unit.life is not None:
                # The sub-powers of `on start` and `on stop` are written once, where
                # the first of the two is.
                if halves:
                    for name, entry in _life_entries(build, namespace, halves):
                        shown = json.dumps(entry, indent=2, ensure_ascii=False)
                        out.add(
                            f",\n  {json.dumps(name)}: {shown.replace('\n', '\n  ')}", item.span
                        )
                    halves = {}
            case checked.PowerEvent():
                block = block_of(item.unit)
                runs = [(0, checked.Block(()))] if block is None else checked.code_runs(block)
                actions = [run for run in runs if isinstance(run, checked.ActionLine)]
                steps = [
                    _ACTION_MARK.format(actions.index(run))
                    if isinstance(run, checked.ActionLine)
                    else _command(build, f"function {function_of(item.unit, run[0])}")
                    for run in runs
                ]
                action = (
                    steps[0] if len(steps) == 1 else {"type": build.type("and"), "actions": steps}
                )
                entry = _event_entry(build, namespace, item, action)
                when = item.condition
                if when is not None:
                    condition = _condition(build, namespace, when, function_of, diagnostics)
                    if condition is not None:
                        entry["condition"] = condition
                shown = json.dumps(entry, indent=2, ensure_ascii=False).replace("\n", "\n  ")
                _with_actions(build, out, f",\n  {json.dumps(item.name)}: {shown}", actions, item)
            case checked.SubPower():
                out.add(f",\n  {json.dumps(item.name)}: ", item.span)
                out.add_written(item.places, item.indent, "  ", item.span)
            case checked.ResourcePower() | checked.TogglePower():
                for name, entry in _value_entries(build, namespace, item, item.name):
                    shown = json.dumps(entry, indent=2, ensure_ascii=False).replace("\n", "\n  ")
                    out.add(f",\n  {json.dumps(name)}: {shown}", item.span)
    out.add("\n}", power.span)
    return checked.JsonFile(
        power.module,
        build.folder("power"),
        power.name,
        out.text,
        power.span,
        power.span,
        tuple(out.places),
    )


def _life_entries(
    build: OriginsBuild, namespace: str, halves: dict[str, str]
) -> list[tuple[str, dict[str, Any]]]:
    """The sub-powers that run `on start` and `on stop`: each runs the function of
    its half, the one `LIFE_SUB_POWERS` names, on the events the build names."""
    events = dict(build.events)
    made: list[tuple[str, dict[str, Any]]] = []
    for name, words in build.life:
        call = _command(build, f"function {halves[LIFE_SUB_POWERS[name]]}")
        entry: dict[str, Any] = {"type": events[words[0]].type}
        for word in words:
            info = events[word]
            entry[info.action] = _runs(build, namespace, info, call)
        made.append((name, entry))
    return made


_ACTION_MARK = "<action {}>"
"""Where the JSON of an action line goes in the sub-power of its `on` block,
before it is written in. Nothing else in that sub-power has a `<`."""


def _with_actions(
    build: OriginsBuild,
    out: _Pieces,
    text: str,
    actions: list[checked.ActionLine],
    event: checked.PowerEvent,
) -> None:
    """Write the sub-power of an `on` block, with the action lines written in at
    their marks, each piece of them put down to the place it came from."""
    done = 0
    for number, action in enumerate(actions):
        mark = json.dumps(_ACTION_MARK.format(number))
        at = text.index(mark, done)
        out.add(text[done:at], event.span)
        line = text[text.rindex("\n", 0, at) + 1 : at]
        indent = " " * (len(line) - len(line.lstrip(" ")))
        name = action.name if ":" in action.name else f"{build.default_namespace}:{action.name}"
        out.add(f'{{\n{indent}  "type": ', action.span)
        out.add(json.dumps(name), action.name_span)
        inner = _inner(action.text)
        if inner is not None:
            start, end, dedent = inner
            out.add(f",\n{indent}  ", action.span)
            out.add_written(_slice(action.places, start, end), dedent, f"{indent}  ", action.span)
        out.add(f"\n{indent}}}", action.span)
        done = at + len(mark)
    out.add(text[done:], event.span)


def lone_power_file(
    build: OriginsBuild,
    namespace: str,
    item: checked.ResourcePower | checked.TogglePower,
) -> checked.JsonFile:
    """The JSON file of a `resource` or `toggle` line at the top level of a file."""
    match item:
        case checked.ResourcePower():
            ((_, entry),) = _value_entries(build, namespace, item, "")
            power: dict[str, Any] = {"type": entry.pop("type"), "hidden": True, **entry}
        case checked.TogglePower():
            power = {"type": build.type("multiple"), "hidden": True}
            power.update(_value_entries(build, namespace, item, ""))
    out = _Pieces()
    out.add(json.dumps(power, indent=2, ensure_ascii=False), item.span)
    return checked.JsonFile(
        item.module,
        build.folder("power"),
        item.name,
        out.text,
        item.span,
        item.span,
        tuple(out.places),
    )


def _value_entries(
    build: OriginsBuild,
    namespace: str,
    item: checked.ResourcePower | checked.TogglePower,
    name: str,
) -> list[tuple[str, dict[str, Any]]]:
    """The powers a `resource` or `toggle` line builds, each with its name in the
    power it is in. `name` is the line's name there, which is empty at the
    top level of a file."""
    match item:
        case checked.ResourcePower():
            entry: dict[str, Any] = {
                "type": build.type("resource"),
                "min": item.lowest,
                "max": item.highest,
            }
            if item.start is not None:
                entry["start_value"] = item.start
            if item.shown:
                entry["hud_render"] = {"should_render": True}
            return [(name, entry)]
        case checked.TogglePower():
            objective = item.value.objective(namespace)
            key_name, gained_name = toggle_names(name)
            key = dict(build.events)["key"]
            gained = dict(build.events)["gained"]
            assert key.key is not None, "the data of a build says where a key goes"
            # A `bool` per entity is true when its score is 1, and an entity
            # without the score reads as false. The key makes either one the
            # other.
            flip = (
                f"execute store success score @s {objective} unless score @s {objective} matches 1"
            )
            start = f"scoreboard players set @s {objective} {int(item.default)}"
            return [
                (
                    key_name,
                    {
                        "type": key.type,
                        key.key: dict(build.keys)[item.key],
                        key.action: _command(build, flip),
                    },
                ),
                (gained_name, {"type": gained.type, gained.action: _command(build, start)}),
            ]


def _command(build: OriginsBuild, text: str) -> dict[str, Any]:
    """The action that runs a command as the entity."""
    return {"type": build.type("execute_command"), "command": text}


def _condition(
    build: OriginsBuild,
    namespace: str,
    condition: checked.WhenCondition,
    function_of: Callable[[checked.Unit, int], str],
    diagnostics: Diagnostics,
) -> dict[str, Any] | None:
    """The condition a `when` builds, or `None` when a word in it is not one of the
    build's, which is reported."""
    alone, numbers = condition_words(build)
    entry: dict[str, Any]
    match condition:
        case checked.WhenWord(word=word, span=span):
            if word not in alone:
                _not_a_condition(word, span, alone, numbers, diagnostics)
                return None
            entry = {"type": alone[word]}
        case checked.WhenCompare(word=word, comparison=comparison, number=number, span=span):
            if word not in numbers:
                _not_a_condition(word, span, alone, numbers, diagnostics, compared=True)
                return None
            full, kind = numbers[word]
            if number.type is Type.FLOAT and kind == "int":
                diagnostics.error(
                    f"`{word}` is a whole number",
                    span,
                    f"Compare it with a whole number, as in `{word} {comparison} 6`.",
                )
                return None
            compare_to = number.value / floats.SCALE if number.type is Type.FLOAT else number.value
            entry = {"type": full, "comparison": comparison, "compare_to": compare_to}
        case checked.WhenResource(value=value, comparison=comparison, number=number):
            assert value.resource is not None
            entry = {
                "type": build.type("resource_condition"),
                "resource": f"{namespace}:{'/'.join(value.resource)}",
                "comparison": comparison,
                "compare_to": number,
            }
        case checked.WhenTest(unit=unit):
            entry = {
                "type": build.type("command_condition"),
                "command": f"function {function_of(unit, 0)}",
                "comparison": "==",
                "compare_to": 1,
            }
        case checked.WhenGroup(every=every, parts=parts):
            found = [_condition(build, namespace, part, function_of, diagnostics) for part in parts]
            if any(part is None for part in found):
                return None
            entry = {"type": build.type("all_of" if every else "any_of"), "conditions": found}
    if condition.inverted:
        entry["inverted"] = True
    return entry


def _not_a_condition(
    word: str,
    span: Span,
    alone: dict[str, str],
    numbers: dict[str, tuple[str, str]],
    diagnostics: Diagnostics,
    *,
    compared: bool = False,
) -> None:
    """Report a word of a `when` that is no condition of the build, or not of that kind."""
    if word in numbers:
        diagnostics.error(
            f"`{word}` is a number, so it needs a comparison",
            span,
            f"It is written as in `{word} < 6`.",
        )
        return
    if compared and word in alone:
        diagnostics.error(
            f"`{word}` is true or false, so it is not compared",
            span,
            f"Write `{word}` on its own, or `!{word}`.",
        )
        return
    choices = numbers if compared else alone
    found = difflib.get_close_matches(word, [*alone, *numbers], n=1, cutoff=0.75)
    diagnostics.error(
        f"`{word}` is not a name of this file or a condition of Origins",
        span,
        f"Did you mean `{found[0]}`?"
        if found
        else "The conditions of Origins that are "
        + ("compared with a number" if compared else "one word")
        + f" are {listed(sorted(choices))}.",
    )


def _event_entry(
    build: OriginsBuild, namespace: str, event: checked.PowerEvent, action: str | dict[str, Any]
) -> dict[str, Any]:
    """The sub-power of an `on` block, which runs `action` as the entity the event is about."""
    info = dict(build.events)[event.event]
    entry: dict[str, Any] = {"type": info.type}
    if info.every is not None:
        entry[info.every] = 1 if event.every is None else event.every
    if info.cooldown is not None and event.cooldown is not None:
        entry[info.cooldown] = event.cooldown
    if info.key is not None and event.key is not None:
        entry[info.key] = dict(build.keys)[event.key]
    entry[info.action] = _runs(build, namespace, info, action)
    return entry


def _runs(
    build: OriginsBuild, namespace: str, info: EventInfo, call: str | dict[str, Any]
) -> str | dict[str, Any]:
    """An action, run as the entity the event is about."""

    def command(text: str) -> dict[str, Any]:
        return _command(build, text)

    match info.runs_as:
        case None:
            return call
        case "target":
            return {"type": build.type("target_action"), "action": call}
        case _:
            tag = target_tag(namespace)

            def on_target(text: str) -> dict[str, Any]:
                return {"type": build.type("target_action"), "action": command(text)}

            return {
                "type": build.type("and"),
                "actions": [
                    on_target(f"tag @s add {tag}"),
                    {"type": build.type("actor_action"), "action": call},
                    on_target(f"tag @s remove {tag}"),
                ],
            }


def origin_file(build: OriginsBuild, namespace: str, origin: checked.Origin) -> checked.JsonFile:
    """The JSON file of an `origin` block: an entry for each line of settings but
    `choosable in`, and the entries of its `json { ... }`, in order."""
    out = _Pieces()
    out.add("{", origin.span)
    first = True
    for item in origin.items:
        first = _entry(out, item, namespace, first)
    out.add("}" if first else "\n}", origin.span)
    folder = build.folder("origin")
    return checked.JsonFile(
        origin.module, folder, origin.name, out.text, origin.span, origin.span, tuple(out.places)
    )


def _origin_id(namespace: str, origin: checked.Origin) -> str:
    return f"{namespace}:{origin.module.slashed}/{origin.name}"


def layer_files(
    build: OriginsBuild,
    namespace: str,
    layers: tuple[checked.Layer, ...],
    origins: tuple[checked.Origin, ...],
    diagnostics: Diagnostics,
) -> list[checked.JsonFile]:
    """The JSON file of each `layer` block, and of each layer of another namespace
    that an origin is `choosable in`.

    An origin `choosable in` a layer block is added to that layer's `origins`.
    A layer of another namespace gets a file with `"replace": false` and the
    origins of the pack that are choosable in it, which Origins adds to that
    layer's own.
    """
    folder = build.folder("layer")
    # The origins that are choosable in each layer, by the layer's full name.
    choosable: dict[str, list[tuple[checked.Origin, checked.Reference]]] = {}
    for origin in origins:
        for layer in origin.layers:
            choosable.setdefault(layer.id(namespace), []).append((origin, layer))
    made: list[checked.JsonFile] = []
    for layer in layers:
        added = choosable.pop(f"{namespace}:{layer.module.slashed}/{layer.name}", [])
        out = _Pieces()
        out.add("{", layer.span)
        first = True
        listed = False
        for item in layer.items:
            if isinstance(item, checked.Field) and item.field == "origins":
                listed = True
                # The origins it lists, then those that are choosable in it.
                last = item.pieces[-1]
                first = _entry(
                    out, checked.Field(item.field, item.pieces[:-1], item.span), namespace, first
                )
                for origin, at in added:
                    out.add(f", {json.dumps(_origin_id(namespace, origin))}", at.span)
                piece, span = last
                assert isinstance(piece, str)
                out.add(piece, span)
                continue
            if isinstance(item, checked.MoreFields) and "origins" in item.fields and added:
                listed = True
                diagnostics.error(
                    f"the layer `{layer.name}` lists its origins in `json {{ ... }}`, so "
                    "`choosable in` cannot add to them",
                    added[0][1].span,
                    f"Write the origins of `{layer.name}` in a line `origins ...` of the layer, "
                    "or list this origin there.",
                )
            first = _entry(out, item, namespace, first)
        if added and not listed:
            out.add("\n  " if first else ",\n  ", added[0][1].span)
            out.add('"origins": [', added[0][1].span)
            for number, (origin, at) in enumerate(added):
                shown = json.dumps(_origin_id(namespace, origin))
                out.add(shown if number == 0 else f", {shown}", at.span)
            out.add("]", added[0][1].span)
            first = False
        out.add("}" if first else "\n}", layer.span)
        made.append(
            checked.JsonFile(
                layer.module,
                folder,
                layer.name,
                out.text,
                layer.span,
                layer.span,
                tuple(out.places),
                check=not layer.broken,
            )
        )
    for full, added in choosable.items():
        at = added[0][1]
        if full.startswith(f"{namespace}:"):
            diagnostics.error(
                f"`{full}` is not a `layer` block, so `choosable in` cannot add to it",
                at.span,
                "An origin can be added to a layer of this pack only when the layer is "
                f"declared with `layer {full.rsplit('/', 1)[-1].split(':')[-1]} {{ ... }}`. "
                "Otherwise, list the origin in the layer's own `origins`.",
            )
            continue
        out = _Pieces()
        out.add('{\n  "replace": false,\n  "origins": [', at.span)
        for number, (origin, place) in enumerate(added):
            shown = json.dumps(_origin_id(namespace, origin))
            out.add(shown if number == 0 else f", {shown}", place.span)
        out.add("]\n}", at.span)
        made.append(
            checked.JsonFile(
                added[0][0].module,
                folder,
                full.rsplit("/", 1)[-1].split(":")[-1],
                out.text,
                at.span,
                at.span,
                tuple(out.places),
                full=full,
            )
        )
    return made


def block_files(
    build: OriginsBuild,
    namespace: str,
    program: checked.Program,
    function_of: Callable[[checked.Unit, int], str],
    diagnostics: Diagnostics,
) -> list[checked.JsonFile]:
    """The JSON files of every `power`, `origin` and `layer` block.

    A block whose file a `json` declaration of the same file writes too is
    reported, and left out.
    """
    made: list[checked.JsonFile] = []
    kept: dict[str, list[Any]] = {"power": [], "origin": [], "layer": []}
    for kind, blocks in (
        ("power", (*program.powers, *program.lone_powers)),
        ("origin", program.origins),
        ("layer", program.layers),
    ):
        folder = build.folder(kind)
        written = {
            (file.module.path, file.name): file.span
            for file in program.json_files
            if file.folder == folder
        }
        for block in blocks:
            first = written.get((block.module.path, block.name))
            if first is None:
                kept[kind].append(block)
                continue
            article = "an" if folder[0] in "aeiou" else "a"
            diagnostics.error(
                f"there is already {article} `{folder}` file called `{block.name}` in this file",
                block.span,
                f"The `json {folder}` on line {first.line} is written to the same file. "
                "Give one of them another name.",
            )
    code = {id(body.unit): body.block for body in program.bodies}
    made += (
        power_file(
            build, namespace, power, function_of, lambda unit: code.get(id(unit)), diagnostics
        )
        if isinstance(power, checked.Power)
        else lone_power_file(build, namespace, power)
        for power in kept["power"]
    )
    made += (origin_file(build, namespace, origin) for origin in kept["origin"])
    made += layer_files(build, namespace, tuple(kept["layer"]), program.origins, diagnostics)
    return made


def has_command(
    build: OriginsBuild, namespace: str, test: checked.HasTest
) -> checked.MinecraftText:
    """The command that gives back how many of the entities a selector finds pass
    a test of the module: `power has @s mypack:main/smoke`."""
    tests = dict(build.tests)
    layer = tests["layer"] if test.layer is None else test.layer.id(namespace)
    command = (
        tests[test.word]
        .replace(f"<{test.word}>", test.name.id(namespace))
        .replace("<layer>", layer)
    )
    return _spliced(command, "<targets>", test.selector)


def _spliced(command: str, placeholder: str, text: checked.MinecraftText) -> checked.MinecraftText:
    """A command with text for Minecraft where its placeholder is."""
    before, after = command.split(placeholder)
    if isinstance(text, str):
        return before + text + after
    joined: list[str | checked.Expression] = []
    for part in (before, *text.parts, after):
        if isinstance(part, str) and joined and isinstance(joined[-1], str):
            joined[-1] += part
        elif part != "":
            joined.append(part)
    return checked.Template(tuple(joined))


def resource_command(
    build: OriginsBuild,
    namespace: str,
    verb: str,
    value: checked.EntityValue,
    target: checked.MinecraftText,
    number: int = 0,
) -> checked.MinecraftText:
    """A command that reads a resource, `get`, or changes it by a number: `set`
    or `change`. `target` is one entity."""
    assert value.resource is not None
    command = (
        dict(build.resources)[verb]
        .replace("<resource>", f"{namespace}:{'/'.join(value.resource)}")
        .replace("<value>", str(number))
    )
    return _spliced(command, "<target>", target)


def resource_operation(
    build: OriginsBuild,
    namespace: str,
    value: checked.EntityValue,
    target: checked.MinecraftText,
    operation: str,
) -> tuple[checked.MinecraftText, str]:
    """The command that puts a score into a resource with an operation such as
    `-=`: the text before the score, and the text after it."""
    assert value.resource is not None
    command = (
        dict(build.resources)["operation"]
        .replace("<resource>", f"{namespace}:{'/'.join(value.resource)}")
        .replace("<operation>", operation)
    )
    before, after = command.split("<score>")
    return _spliced(before, "<target>", target), after
