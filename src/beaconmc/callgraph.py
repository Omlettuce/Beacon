"""Which function calls which, and the check that none of them calls itself.

Parameters and local variables live in fixed scores, one set for each
function. A function that called itself, directly or through other
functions, would overwrite its own variables, so that is a build error.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator, Mapping

from beaconmc import checked
from beaconmc.diagnostics import Diagnostics
from beaconmc.source import Span

_HINT = (
    "A Beacon function cannot call itself, directly or through other functions, because "
    "its parameters and variables have one fixed place each. Use a `while` or `for` loop."
)

type Graph = Mapping[checked.Unit, Mapping[checked.Unit, Span]]


def call_graph(program: checked.Program) -> Graph:
    """For every function and entry block: what it calls, and where the first such call is."""
    graph: dict[checked.Unit, dict[checked.Unit, Span]] = {}
    for body in program.bodies:
        calls = graph.setdefault(body.unit, {})
        for unit, span in _calls_in_block(body.block):
            calls.setdefault(unit, span)
        for unit, span in body.left_out_calls:
            calls.setdefault(unit, span)
    return graph


def check_recursion(program: checked.Program, diagnostics: Diagnostics) -> None:
    """Report every circle of calls, once, at the first call of the circle."""
    graph = call_graph(program)
    reported: set[checked.Unit] = set()
    for start in graph:
        if start in reported:
            continue
        circle = _circle(graph, start)
        if circle is None:
            continue
        reported.update(circle)
        same_file = all(unit.module is start.module for unit in circle)
        names = [f"`{unit.name if same_file else unit.dotted}`" for unit in circle]
        if len(circle) == 1:
            message = f"{names[0]} calls itself"
        else:
            message = f"{names[0]} calls " + ", which calls ".join(names[1:])
            message += f", which calls {names[0]} again"
        diagnostics.error(message, graph[start][circle[1 % len(circle)]], _HINT)


def _circle(graph: Graph, start: checked.Unit) -> list[checked.Unit] | None:
    """The shortest chain of calls that leads from a function back to itself."""
    queue: deque[list[checked.Unit]] = deque([[start]])
    seen = {start}
    while queue:
        chain = queue.popleft()
        for callee in graph.get(chain[-1], {}):
            if callee is start:
                return chain
            if callee not in seen:
                seen.add(callee)
                queue.append([*chain, callee])
    return None


def _calls_in_block(block: checked.Block) -> Iterator[tuple[checked.Unit, Span]]:
    for statement in block.statements:
        match statement:
            case checked.Assign(target=target, value=value):
                if isinstance(target, checked.EntityTarget | checked.PoseTarget):
                    yield from _calls_in_text(target.selector)
                yield from _calls_in(value)
            case checked.CallStatement(unit=unit, arguments=arguments, span=span):
                for argument in arguments:
                    yield from _calls_in(argument)
                yield unit, span
            case checked.If(condition=condition, then=then, otherwise=otherwise):
                yield from _calls_in(condition)
                yield from _calls_in_block(then)
                if otherwise is not None:
                    yield from _calls_in_block(otherwise)
            case checked.Loop(
                start=start, condition=condition, changes=changes, moves=moves, body=body
            ):
                if start is not None:
                    yield from _calls_in_block(checked.Block((start,)))
                yield from _calls_in(condition)
                yield from _calls_in_block(body)
                yield from _calls_in_block(checked.Block(changes))
                for move in moves:
                    yield from _calls_in_text(move)
            case checked.Return(value=value):
                if value is not None:
                    yield from _calls_in(value)
            case checked.Context(body=body, modifiers=modifiers):
                yield from _calls_in_text(modifiers)
                yield from _calls_in_block(body)
            case checked.Inline(block=body):
                yield from _calls_in_block(body)
            case checked.Command(parts=parts):
                for part in parts:
                    if not isinstance(part, str):
                        yield from _calls_in(part)
            case checked.Break() | checked.Continue() | checked.ActionLine():
                pass


def _calls_in(expression: checked.Expression) -> Iterator[tuple[checked.Unit, Span]]:
    match expression:
        case checked.CallValue(unit=unit, arguments=arguments, span=span):
            for argument in arguments:
                yield from _calls_in(argument)
            yield unit, span
        case (
            checked.Negate(operand=operand)
            | checked.Not(operand=operand)
            | checked.ToFloat(operand=operand)
            | checked.Round(operand=operand)
        ):
            yield from _calls_in(operand)
        case (
            checked.Arithmetic(left=left, right=right)
            | checked.Comparison(left=left, right=right)
            | checked.Logic(left=left, right=right)
        ):
            yield from _calls_in(left)
            yield from _calls_in(right)
        case checked.Maths(arguments=arguments):
            # The function is part of Beacon, and it changes nothing a
            # program can read. Only its arguments can call something.
            for argument in arguments:
                yield from _calls_in(argument)
        case checked.Vector(x=x, y=y, z=z):
            yield from _calls_in(x)
            yield from _calls_in(y)
            yield from _calls_in(z)
        case checked.Scaled(vector=vector, number=number, number_first=number_first):
            for part in (number, vector) if number_first else (vector, number):
                yield from _calls_in(part)
        case checked.Part(vector=vector):
            yield from _calls_in(vector)
        case (
            checked.EntityRead(selector=text)
            | checked.MinecraftTest(text=text)
            | checked.HasTest(selector=text)
            | checked.Pose(selector=text)
            | checked.Direction(selector=text)
        ):
            yield from _calls_in_text(text)
        case checked.Literal() | checked.VariableRead():
            pass


def _calls_in_text(text: checked.MinecraftText) -> Iterator[tuple[checked.Unit, Span]]:
    """The calls in the `${...}` parts of text for Minecraft."""
    if isinstance(text, checked.Template):
        for part in text.parts:
            if not isinstance(part, str):
                yield from _calls_in(part)


def has_call(expression: checked.Expression) -> bool:
    """Whether working out an expression calls a function."""
    return next(_calls_in(expression), None) is not None
