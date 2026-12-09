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
