# python_param_types Design

Pure standard-library unit (`ast` only). No file reads, no imports of `datetime`, `pathlib` or `re`.
The blocked word set is fixed: `{"date", "datetime", "Path"}`, plus the dotted name `re.Pattern`.

There are two functions:
- `annotation_blocked` decides whether one annotation string is blocked.
- `python_param_types` parses the signature, walks the parameters in order, and calls `annotation_blocked` for each one.

The helper takes a **string**, not an `ast` node, so that it can be tested on its own with JSON cases.

Dry run, input `born: date, users_dir: Path, n: int = 3`:
1. `python_param_types` parses `def _f(born: date, users_dir: Path, n: int = 3):\n    pass\n`.
2. It collects the annotated parameters in order: `born`, `users_dir`, `n`.
3. It calls `annotation_blocked("date")` and gets True.
4. It calls `annotation_blocked("Path")` and gets True.
5. It calls `annotation_blocked("int")` and gets False.
6. It returns `[{"param": "born", "annotation": "date"}, {"param": "users_dir", "annotation": "Path"}]`.

The annotation text in the output is always `ast.unparse(annotation_node)`. That text is also what is passed to `annotation_blocked`, so input and display use the same format.

### annotation_blocked
- 拿到：annotation: str
- 交出：bool
- 要做的事：`annotation` is one annotation written as Python source (for example `"list[date]"`). It is never None. It may be `""` or not valid syntax. Use a set intersection instead of per-node `isinstance` checks joined by `and`/`or`. Steps: in a `try` block, set `tree = ast.parse(annotation, mode="eval")`; on `SyntaxError` return `False` (this also covers `""`); set `nodes = list(ast.walk(tree.body))`; build one set `found = {ast.unparse(n) for n in nodes} | {getattr(n, "attr", "") for n in nodes}`. Here `ast.unparse` of an `ast.Name` is its `id`, `ast.unparse` of an `ast.Attribute` is its dotted text such as `re.Pattern`, and `getattr(..., "attr", "")` gives the last word of every `ast.Attribute` (for example `date` from `datetime.date`); context and operator nodes give `""`. Return `not found.isdisjoint({"date", "datetime", "Path", "re.Pattern"})`. Do not write any `if`, `and` or `or` in this function; the only branches are the `try/except` and the two comprehension `for`s, which is 4 paths. A string constant `"'date'"` unparses to `'date'` with quotes, so it is not blocked. Bare `Pattern` and other dotted names such as `re.Match` are not in the set, so they are not blocked.
- 例子：`annotation_blocked("date")` -> `True`; `annotation_blocked("datetime.datetime")` -> `True`; `annotation_blocked("datetime.date")` -> `True`; `annotation_blocked("pathlib.Path")` -> `True`; `annotation_blocked("re.Pattern")` -> `True`; `annotation_blocked("list[date]")` -> `True`; `annotation_blocked("Path | None")` -> `True`; `annotation_blocked("dict[str, list[datetime]]")` -> `True`; `annotation_blocked("int")` -> `False`; `annotation_blocked("Pattern")` -> `False`; `annotation_blocked("re.Match")` -> `False`; `annotation_blocked("UserRecord")` -> `False`; `annotation_blocked("'date'")` -> `False`; `annotation_blocked("")` -> `False`; `annotation_blocked("list[")` -> `False`

### python_param_types
- 拿到：params: str
- 交出：list[dict] (each dict is exactly `{"param": str, "annotation": str}`; `[]` when nothing is blocked or the signature does not parse)
- 要做的事：`params` is a parameter list without the surrounding parentheses (for example `"born: date, users_dir: Path, n: int = 3"`). It is never None and may be `""`. Use `filter(None, ...)` to drop the missing `*args`/`**kwargs` slots instead of an `is not None and ...` condition, and use a plain `for` loop with `continue` instead of a filtered comprehension. Steps:
  - Build `source = f"def _f({params}):\n    pass\n"`.
  - In a `try` block, set `tree = ast.parse(source)`; on `SyntaxError` return `[]`.
  - Set `args = tree.body[0].args` and `result = []`.
  - Loop `for a in filter(None, [*args.posonlyargs, *args.args, args.vararg, *args.kwonlyargs, args.kwarg]):`. This one flat list literal keeps signature order: positional-only, normal, `*args`, keyword-only, `**kwargs`.
  - Inside the loop: if `a.annotation is None`, `continue`.
  - Otherwise set `text = ast.unparse(a.annotation)`.
  - If `annotation_blocked(text)` is True, append `{"param": a.arg, "annotation": text}`. Call that sibling function rather than re-implementing the name check.
  - After the loop return `result`.
  
  Do not use `and`, `or`, a ternary or a comprehension in this function. The paths are base + `except` + `for` + two `if`s, which is 5. Defaults such as `= 3` are ignored, and parameters with no annotation are skipped.
- 例子：`python_param_types("born: date, users_dir: Path, n: int = 3")` -> `[{"param": "born", "annotation": "date"}, {"param": "users_dir", "annotation": "Path"}]`; `python_param_types("a: int, /, b: re.Pattern, *args: list[date], k: datetime.datetime, **kw: pathlib.Path | None")` -> `[{"param": "b", "annotation": "re.Pattern"}, {"param": "args", "annotation": "list[date]"}, {"param": "k", "annotation": "datetime.datetime"}, {"param": "kw", "annotation": "pathlib.Path | None"}]`; `python_param_types("x, y: int, *, z: str = 'a'")` -> `[]`; `python_param_types("rec: UserRecord, p: Pattern")` -> `[]`; `python_param_types("")` -> `[]`; `python_param_types("born: date)")` -> `[]`; `python_param_types("d: datetime.date, *, when: datetime | None = None")` -> `[{"param": "d", "annotation": "datetime.date"}, {"param": "when", "annotation": "datetime | None"}]`

## 要求對到哪個函式
- 1: python_param_types
- 2: python_param_types
- 3: python_param_types
- 4: annotation_blocked, python_param_types
- 5: python_param_types
