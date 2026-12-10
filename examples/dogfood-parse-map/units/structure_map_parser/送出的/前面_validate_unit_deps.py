def duplicate_name_errors(units):
    names = [u["name"] for u in units]
    return [f"結構圖.md 單元名稱重複：「{name}」" for name in dict.fromkeys(names) if names.count(name) > 1]


def unknown_dep_errors(units):
    declared = {u["name"] for u in units}
    return [f"結構圖.md 單元「{u['name']}」依賴未知的單元「{d}」" for u in units for d in u["deps"] if d not in declared]


def cycle_errors(units):
    declared = {u["name"] for u in units}
    graph = {u["name"]: [d for d in u["deps"] if d in declared] for u in units}
    try:
        graphlib.TopologicalSorter(graph).prepare()
    except graphlib.CycleError as exc:
        return [f"結構圖.md 單元依賴出現循環（涉及「{exc.args[1][0]}」）"]
    return []
