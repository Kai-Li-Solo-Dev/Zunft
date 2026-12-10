# python_param_types Specification

## Goal
- Python cases pass their arguments as JSON values, so a parameter annotated with a type JSON cannot carry
  (a date, a path, a compiled regex) can never receive what it declares. Find those parameters by reading the
  signature with Python's own parser, not with text matching. Used by the Python runner for precheck and the real exam.
- Done when `python_param_types` passes its cases.

## Requirements
1. **`python_param_types(params: str) -> list[dict]`** — required entry point. `params` is the parameter list as
   written in the design, without parentheses (example: `born: date, users_dir: Path, n: int = 3`).
2. Parse `f"def _f({params}):\n    pass\n"` with `ast.parse`. If it raises `SyntaxError`, return `[]` (a broken
   signature is reported elsewhere, when the stub fails to compile).
3. Look at every parameter that has an annotation, in signature order: positional-only, normal, `*args`,
   keyword-only, `**kwargs`.
4. A parameter is blocked when anywhere inside its annotation there is a name `date`, `datetime` or `Path`
   (an `ast.Name` with that `id`, or an `ast.Attribute` whose `attr` is that word), or the dotted name `re.Pattern`.
   This covers `date`, `datetime`, `datetime.date`, `datetime.datetime`, `Path`, `pathlib.Path`, `re.Pattern`,
   and the same names inside other types such as `list[date]` or `Path | None`.
5. Return one dict per blocked parameter, in signature order: `{"param": <parameter name>, "annotation": ast.unparse(<annotation>)}`.
   Return `[]` when nothing is blocked.

## Scope & Boundaries
- Pure function, standard library only (`ast`); no file reads, no imports of the named modules.
- Only the six names above, the same list the old precheck used; other types (for example a `TypedDict` name) are
  not blocked.
