from typing import Dict, List


def validate_graph(recipes):
    graph, all_deps, ok = {}, set(), isinstance(recipes, list)
    try:
        for r in recipes:
            name, deps = r["name"], r["deps"]
            ok = all((ok, isinstance(r, dict), isinstance(name, str), bool(name), name not in graph, isinstance(deps, list)))
            graph[name] = r
            all_deps.update(deps)
    except (KeyError, TypeError) as exc:
        raise ValueError("invalid recipe") from exc
    if not all((ok, all_deps.issubset(graph))):
        raise ValueError("invalid recipe graph")
    return graph


def plan_order(graph, target):
    if target not in graph:
        raise ValueError("target not found")
    result = []
    visited = set()
    visiting = set()
    stack = [(target, 0)]
    visiting.add(target)
    while stack:
        node, idx = stack[-1]
        deps = graph[node]["deps"]
        if idx < len(deps):
            dep = deps[idx]
            stack[-1] = (node, idx + 1)
            if dep in visiting:
                raise ValueError("cycle detected")
            if dep not in visited:
                visiting.add(dep)
                stack.append((dep, 0))
        else:
            stack.pop()
            visiting.remove(node)
            visited.add(node)
            result.append(graph[node]["name"])
    return result


def build_execution_plan(recipes, target):
    graph = validate_graph(recipes)
    order = plan_order(graph, target)
    return [
        {
            "step": idx,
            "recipe": name,
            "commands": list(graph[name].get("commands", [])),
        }
        for idx, name in enumerate(order, start=1)
    ]
