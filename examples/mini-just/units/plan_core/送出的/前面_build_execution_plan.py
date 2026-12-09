def validate_graph(recipes: List[Dict]) -> Dict[str, Dict]:
    if not isinstance(recipes, list):
        raise ValueError("recipes must be a list")
    graph: Dict[str, Dict] = {}
    for recipe in recipes:
        if not isinstance(recipe, dict):
            raise ValueError("each recipe must be a dict")
        name = recipe.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("recipe name must be a non-empty string")
        if name in graph:
            raise ValueError("duplicate recipe name: {0}".format(name))
        deps = recipe.get("deps")
        if not isinstance(deps, list):
            raise ValueError("deps must be a list")
        for dep in deps:
            if not isinstance(dep, str):
                raise ValueError("each dep must be a string")
        graph[name] = recipe
    for name, recipe in graph.items():
        for dep in recipe["deps"]:
            if dep not in graph:
                raise ValueError("unknown dependency: {0}".format(dep))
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
