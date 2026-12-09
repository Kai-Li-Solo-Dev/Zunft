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
