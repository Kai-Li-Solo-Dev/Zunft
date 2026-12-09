### validate_graph
- 拿到：recipes: List[Dict]
- 交出：Dict[str, Dict]
- 要做的事：Initialize `graph, all_deps, ok = {}, set(), isinstance(recipes, list)`; inside a single `try: for r in recipes:` extract `name, deps = r["name"], r["deps"]`, update `ok = all((ok, isinstance(r, dict), isinstance(name, str), bool(name), name not in graph, isinstance(deps, list)))`, store `graph[name] = r`, and `all_deps.update(deps)`; catch `(KeyError, TypeError)` and raise `ValueError("invalid recipe")`; after loop, `if not all((ok, all_deps.issubset(graph))): raise ValueError("invalid recipe graph")` (do NOT use `and`/`or` chains); return `graph`.
- 例子：
  ```python
  validate_graph([{"name": "a", "deps": []}]) == {"a": {"name": "a", "deps": []}}
  validate_graph([{"name": "a", "deps": ["b"]}])  # raises ValueError
  validate_graph([{"name": "", "deps": []}])  # raises ValueError
  validate_graph([{"name": "a", "deps": []}, {"name": "a", "deps": []}])  # raises ValueError
  ```
- compare：路數 4、巢狀 2、行數 13（勝出：B）

### plan_order
- 拿到：`graph: dict`, `target: str`
- 交出：List[str]
- 要做的事：Verify target is in graph (else raise ValueError); traverse dependencies in declared order using iterative DFS with visiting and visited sets; raise ValueError("cycle detected") if cycle found; return deduplicated post-order recipe names (dependencies before dependents, diamond dependencies appear only once).
- 例子：
  ```python
  plan_order({"a": {"name": "a", "deps": []}}, "a") == ["a"]
  plan_order({"a": {"name": "a", "deps": ["b"]}, "b": {"name": "b", "deps": []}}, "a") == ["b", "a"]
  plan_order({"a": {"name": "a", "deps": ["b"]}, "b": {"name": "b", "deps": ["a"]}}, "a")  # raises ValueError("cycle detected")
  plan_order({"a": {"name": "a", "deps": ["b", "c"]}, "b": {"name": "b", "deps": ["c"]}, "c": {"name": "c", "deps": []}}, "a") == ["c", "b", "a"]
  ```

### build_execution_plan
- 拿到：recipes: List[Dict], target: str
- 交出：List[Dict]
- 要做的事：Call validate_graph(recipes) to get graph; call plan_order(graph, target) to get order; return list of step dicts {"step": idx, "recipe": name, "commands": list(graph[name].get("commands", []))} with 1-based step indices.
- 例子：
  ```python
  build_execution_plan([{"name": "a", "deps": [], "commands": ["echo a"]}], "a") == [{"step": 1, "recipe": "a", "commands": ["echo a"]}]
  build_execution_plan([{"name": "a", "deps": ["b"], "commands": ["echo a"]}, {"name": "b", "deps": [], "commands": ["echo b"]}], "a") == [{"step": 1, "recipe": "b", "commands": ["echo b"]}, {"step": 2, "recipe": "a", "commands": ["echo a"]}]
  ```

## Requirement Coverage
- 1: validate_graph
- 2: plan_order
- 3: build_execution_plan
