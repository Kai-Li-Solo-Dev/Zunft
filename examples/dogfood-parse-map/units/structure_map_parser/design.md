# structure_map_parser design

Pure, zero-I/O parser/validator for bilingual `structure_map.md` / `結構圖.md`. Only stdlib `re` and `graphlib`. All constants (`PLACEHOLDER_SMAP_MARKERS`, `REQUIRED_SECTIONS`, `UNREAD_CHECK_KEYS`, `UNREAD_MARKERS`, `UNIT_ROW_RE`, `NONE_DEP_TOKENS`, `EMPTY_UNITS_ERROR`) come from `import.txt`; never redefine them.

Line convention: lines are separated by `"\n"` only (no `\r` handling beyond `.strip()`).

Error ordering in the final result (dry-run contract): missing/empty section errors (in `REQUIRED_SECTIONS` order) → unread errors (`參考` then `現在`) → placeholder error → empty-units error → duplicate-name errors → unknown-dependency errors → cycle error.

### find_placeholder_marker
- 拿到：text: str
- 交出：str | None
- 要做的事：loop `for marker in PLACEHOLDER_SMAP_MARKERS` in tuple order; if `marker in text` return `marker` immediately; after the loop return `None`; plain substring check (no regex, no lowercasing).
- 例子：`find_placeholder_marker("")` → `None`; `find_placeholder_marker("x 請填寫一個成熟同類產品的結構拆法 y")` → `"請填寫一個成熟同類產品的結構拆法"`; `find_placeholder_marker("請填寫一個成熟同類產品的結構拆法\nDescribe a well-built peer product's layering")` → `"Describe a well-built peer product's layering"`; `find_placeholder_marker("## 1. Reference\nreal text")` → `None`.

### split_h2_sections
- 拿到：text: str
- 交出：dict  (keys are section titles, values are section bodies; both `str`)
- 要做的事：use `re.split(r"(?m)^## ", text)` instead of a manual line loop; discard element `[0]` (text before the first `"## "` heading, ignored); for each remaining chunk do `title, _, body = chunk.partition("\n")`; assign `sections[title.strip()] = body.strip()` (a repeated title overwrites the earlier body); only lines beginning exactly with `"## "` count (`"##x"`, `"### x"`, `"##"` alone are not headings); `"# "` (level-1) lines are not headings and stay inside the preceding body (or are ignored before the first `"## "`); return `sections` (empty dict if no heading). Keys keep the stripped title text verbatim (no lowercasing, no keyword mapping), in first-occurrence order.
- 例子：`split_h2_sections("")` → `{}`; `split_h2_sections("intro\n## A\nline1\nline2\n\n## B\n")` → `{"A": "line1\nline2", "B": ""}`; `split_h2_sections("## A\nx\n## A\ny")` → `{"A": "y"}`; `split_h2_sections("### A\nx")` → `{}`; `split_h2_sections("##A\nx")` → `{}`; full template-like document: `split_h2_sections("# structure_map\n## Title\nstructure_map_parser\n## 1. Reference\nr\n## 2. Current\nc\n## 3. Target\nt\n## 4. Units\n1. a (deps: none): A")` → `{"Title": "structure_map_parser", "1. Reference": "r", "2. Current": "c", "3. Target": "t", "4. Units": "1. a (deps: none): A"}` (exactly the keys `"Title"`, `"1. Reference"`, `"2. Current"`, `"3. Target"`, `"4. Units"`; the `# structure_map` line before the first `"## "` is ignored).

### match_required_sections
- 拿到：sections: dict
- 交出：dict  (`{"matched": dict, "errors": list}`)
- 要做的事：`sections` maps title `str` → body `str` (output of `split_h2_sections`); this is the ONLY parameter; init `matched = {}`, `errors = []`; loop `for key, keywords, label in REQUIRED_SECTIONS` in order; build one alternation regex per section instead of a nested `any(...)` loop: `pat = "|".join(re.escape(k) for k in keywords)`; select the first title in `sections` iteration order whose lowercased text contains any keyword with `title = next((t for t in sections if re.search(pat, t.lower())), None)`; do NOT use an `if title is None` ternary — use `body = sections.get(title, "").strip()` (a `None` title is never a key, so a missing section yields `""`); if `body` is empty append `f"結構圖.md / structure_map.md 缺少或空白段落：「## {label}」"` to `errors`, else set `matched[key] = body`; return `{"matched": matched, "errors": errors}`.
- 例子：`match_required_sections({})` → `{"matched": {}, "errors": ["結構圖.md / structure_map.md 缺少或空白段落：「## 1. Reference Structure / 參考的結構」", "結構圖.md / structure_map.md 缺少或空白段落：「## 2. Current Structure / 現在的結構」", "結構圖.md / structure_map.md 缺少或空白段落：「## 3. Target Structure / 合我們需要的結構」", "結構圖.md / structure_map.md 缺少或空白段落：「## 4. Units / 拆成的單元」"]}`; `match_required_sections({"1. Reference": "r", "2. CURRENT": "c", "3. Target": "t", "4. Units": "u"})` → `{"matched": {"參考": "r", "現在": "c", "合我們需要": "t", "拆成的單元": "u"}, "errors": []}`; `match_required_sections({"1. Reference": "", "現在": "c", "desired": "t", "modules": "u"})` → `{"matched": {"現在": "c", "合我們需要": "t", "拆成的單元": "u"}, "errors": ["結構圖.md / structure_map.md 缺少或空白段落：「## 1. Reference Structure / 參考的結構」"]}`; `match_required_sections({"": "x", "Reference A": "first", "reference B": "second", "current": "c", "target": "t", "units": "u"})` → `{"matched": {"參考": "first", "現在": "c", "合我們需要": "t", "拆成的單元": "u"}, "errors": []}`.

### unread_errors
- 拿到：matched: dict
- 交出：list[str]
- 要做的事：`matched` maps section key `str` → body `str` (the `"matched"` value from `match_required_sections`); this is the ONLY parameter. Use a list comprehension over `UNREAD_CHECK_KEYS` in order (`"參考"` then `"現在"`); include `f"結構圖.md「{key}」段落仍含「沒讀」，必須實際讀過才能開工"` when `key in matched` and `any(m in matched[key] for m in UNREAD_MARKERS)`; at most one error per key; return the list (empty if none).
- 例子：`unread_errors({})` → `[]`; `unread_errors({"參考": "沒讀", "現在": "ok"})` → `["結構圖.md「參考」段落仍含「沒讀」，必須實際讀過才能開工"]`; `unread_errors({"參考": "TODO: unread", "現在": "沒讀 TODO: unread"})` → `["結構圖.md「參考」段落仍含「沒讀」，必須實際讀過才能開工", "結構圖.md「現在」段落仍含「沒讀」，必須實際讀過才能開工"]`; `unread_errors({"合我們需要": "沒讀"})` → `[]`.

### placeholder_errors
- 拿到：text: str
- 交出：list[str]
- 要做的事：call `marker = find_placeholder_marker(text)` (do not re-implement the scan); if `marker is None` return `[]`; else return `[f"structure_map.md still contains unedited placeholder ({marker!r}); follow skills/structure-map/SKILL.md"]`.
- 例子：`placeholder_errors("")` → `[]`; `placeholder_errors("請填寫一個成熟同類產品的結構拆法")` → `["structure_map.md still contains unedited placeholder ('請填寫一個成熟同類產品的結構拆法'); follow skills/structure-map/SKILL.md"]`; `placeholder_errors("Describe a well-built peer product's layering")` → `["structure_map.md still contains unedited placeholder (\"Describe a well-built peer product's layering\"); follow skills/structure-map/SKILL.md"]`.

### parse_meta_deps
- 拿到：meta: str
- 交出：list[str]
- 要做的事：`deps = []`; loop `for seg in re.split(r"[｜|；;]", meta)` (all segments, in order); skip the segment with `continue` unless `DEP_KEY_RE.search(seg)` (one precompiled case-insensitive regex for `"依賴"`/`"dep"` instead of an `or` chain); take the right-hand side of the first colon with `rhs = "".join(re.split(r"[:：]", seg, maxsplit=1)[1:])` (no separate colon check: a segment without `:`/`：` gives `rhs = ""`, which yields only the empty token and is dropped); extend with one comprehension `deps += [name for name in (tok.strip("` ") for tok in re.split(r"[、,，\s]+", rhs)) if name.lower() not in DEP_SKIP_TOKENS]` (`DEP_SKIP_TOKENS` already includes `""`, so no extra emptiness check); return `deps` (tokens from every matching segment, in order, duplicates kept).
- 例子：`parse_meta_deps("")` → `[]`; `parse_meta_deps("lang: python | deps: none")` → `[]`; `parse_meta_deps("lang: python｜依賴：`a`、b, c")` → `["a", "b", "c"]`; `parse_meta_deps("Deps: a；deps: b")` → `["a", "b"]`; `parse_meta_deps("deps a")` → `[]`; `parse_meta_deps("依賴：無")` → `[]`; `parse_meta_deps("deps: -, x")` → `["x"]`; `parse_meta_deps("DEPS: None, 沒有, y")` → `["y"]`; `parse_meta_deps("deps: a, a")` → `["a", "a"]`.

### parse_unit_line
- 拿到：line: str
- 交出：dict | None
- 要做的事：`m = UNIT_ROW_RE.match(line.strip())` (use the shared precompiled regex from `import.txt`; do not build a new pattern; that regex REQUIRES a leading list marker `\d+[.、]` or `[-*]` at the start of the stripped line, followed by OPTIONAL whitespace `\s*`, so `"1、核心（…）：…"` and `"1.parser (…): …"` match while prose lines without a marker like `"Note (x): y"` and `"x (lang: py): z"` never match); if `m is None` return `None`; `meta = m.group(2).strip()`; `desc = m.group(3).strip()`; if `desc` is empty return `None`; `deps = parse_meta_deps(meta)` (call the sibling, do not re-implement dep parsing); return `{"name": m.group(1), "meta": meta, "deps": deps, "desc": desc}` (name is `group(1)`, backticks already excluded by the regex); two early-return `if` checks only, no loops.
- 例子：`parse_unit_line("")` → `None`; `parse_unit_line("just prose")` → `None`; `parse_unit_line("Note (x): y")` → `None`; `parse_unit_line("x (lang: py): z")` → `None`; `parse_unit_line("1、核心（語言：python｜依賴：無）：純規則")` → `{"name": "核心", "meta": "語言：python｜依賴：無", "deps": [], "desc": "純規則"}`; `parse_unit_line("1.parser (deps: none): p")` → `{"name": "parser", "meta": "deps: none", "deps": [], "desc": "p"}`; `parse_unit_line("1. `parser` (lang: python | deps: none): parse things")` → `{"name": "parser", "meta": "lang: python | deps: none", "deps": [], "desc": "parse things"}`; `parse_unit_line("- cli（lang: python；依賴：parser）：入口")` → `{"name": "cli", "meta": "lang: python；依賴：parser", "deps": ["parser"], "desc": "入口"}`; `parse_unit_line("2、 核心 (deps: a, b): core")` → `{"name": "核心", "meta": "deps: a, b", "deps": ["a", "b"], "desc": "core"}`; `parse_unit_line("  * b (deps: a): B  ")` → `{"name": "b", "meta": "deps: a", "deps": ["a"], "desc": "B"}`; `parse_unit_line("1. x (lang: py):")` → `None` (empty description).

### parse_units_section
- 拿到：body: str
- 交出：list[dict]
- 要做的事：use a comprehension: for each `line in body.split("\n")` with `line.strip()` non-empty, call `parse_unit_line(line)` and keep results that are not `None`; preserve line order; return the list.
- 例子：`parse_units_section("")` → `[]`; `parse_units_section("intro\n\n1. a (deps: none): A\n2. b (deps: a): B")` → `[{"name": "a", "meta": "deps: none", "deps": [], "desc": "A"}, {"name": "b", "meta": "deps: a", "deps": ["a"], "desc": "B"}]`.

### duplicate_name_errors
- 拿到：units: list[dict]
- 交出：list[str]
- 要做的事：`names = [u["name"] for u in units]`; iterate `dict.fromkeys(names)` (first-occurrence order, unique) and keep names with `names.count(name) > 1`; return `[f"結構圖.md 單元名稱重複：「{name}」" for each such name]` (exactly once per duplicated name).
- 例子：`duplicate_name_errors([])` → `[]`; `duplicate_name_errors([{"name": "a", "deps": []}, {"name": "b", "deps": []}, {"name": "a", "deps": []}, {"name": "a", "deps": []}])` → `["結構圖.md 單元名稱重複：「a」"]`.

### unknown_dep_errors
- 拿到：units: list[dict]
- 交出：list[str]
- 要做的事：`declared = {u["name"] for u in units}`; use a nested comprehension `for u in units for d in u["deps"] if d not in declared`, producing `f"結構圖.md 單元「{u['name']}」依賴未知的單元「{d}」"`; preserve unit order then dep order; return the list.
- 例子：`unknown_dep_errors([])` → `[]`; `unknown_dep_errors([{"name": "a", "deps": ["x", "b"]}, {"name": "b", "deps": []}])` → `["結構圖.md 單元「a」依賴未知的單元「x」"]`.

### cycle_errors
- 拿到：units: list[dict]
- 交出：list[str]
- 要做的事：`declared = {u["name"] for u in units}`; build `graph = {u["name"]: [d for d in u["deps"] if d in declared] for u in units}` (later duplicate names overwrite earlier ones; unknown deps excluded); `try: graphlib.TopologicalSorter(graph).prepare()`; `except graphlib.CycleError as exc: return [f"結構圖.md 單元依賴出現循環（涉及「{exc.args[1][0]}」）"]`; otherwise return `[]`; no hand-rolled DFS.
- 例子：`cycle_errors([])` → `[]`; `cycle_errors([{"name": "a", "deps": ["b"]}, {"name": "b", "deps": []}])` → `[]`; `cycle_errors([{"name": "a", "deps": ["a"]}])` → `["結構圖.md 單元依賴出現循環（涉及「a」）"]`; `cycle_errors([{"name": "a", "deps": ["zzz"]}])` → `[]`.

### validate_unit_deps
- 拿到：units: list[dict]
- 交出：list[str]
- 要做的事：return `duplicate_name_errors(units) + unknown_dep_errors(units) + cycle_errors(units)` in exactly that order; call the three sibling helpers instead of re-implementing them.
- 例子：`validate_unit_deps([])` → `[]`; `validate_unit_deps([{"name": "a", "deps": ["a", "q"]}, {"name": "a", "deps": []}])` → `["結構圖.md 單元名稱重複：「a」", "結構圖.md 單元「a」依賴未知的單元「q」"]` (graph keeps the later `"a"` with no deps, so no cycle).

### parse_structure_map
- 拿到：text: str
- 交出：dict  (`{"sections": dict, "units": list, "errors": list}`)
- 要做的事：`req = match_required_sections(split_h2_sections(text))`; `matched = req["matched"]`; `errors = list(req["errors"])`; `errors += unread_errors(matched)`; do NOT call `placeholder_errors` or `find_placeholder_marker` here (Requirement 5/8: unedited `init-product` templates must still pass KP1 `check-prep`; placeholder checking belongs to `architect_direct`); use a single conditional expression instead of an if-block for units: `units = parse_units_section(matched["拆成的單元"]) if "拆成的單元" in matched else []`; if `"拆成的單元" in matched and not units` append `EMPTY_UNITS_ERROR` to `errors`; `errors += validate_unit_deps(units)` (call the sibling, do not re-implement duplicate/unknown/cycle checks); return `{"sections": matched, "units": units, "errors": errors}`; error order is: missing/empty section errors → unread errors → empty-units error → duplicate-name errors → unknown-dependency errors → cycle error; never raises on any `str` (all helpers are total).
- 例子：`parse_structure_map("")` → `{"sections": {}, "units": [], "errors": ["結構圖.md / structure_map.md 缺少或空白段落：「## 1. Reference Structure / 參考的結構」", "結構圖.md / structure_map.md 缺少或空白段落：「## 2. Current Structure / 現在的結構」", "結構圖.md / structure_map.md 缺少或空白段落：「## 3. Target Structure / 合我們需要的結構」", "結構圖.md / structure_map.md 缺少或空白段落：「## 4. Units / 拆成的單元」"]}`; `parse_structure_map("## 1. Reference\nr\n## 2. Current\nc\n## 3. Target\nt\n## 4. Units\n1. a (deps: none): A\n2. b (deps: a): B")` → `{"sections": {"參考": "r", "現在": "c", "合我們需要": "t", "拆成的單元": "1. a (deps: none): A\n2. b (deps: a): B"}, "units": [{"name": "a", "meta": "deps: none", "deps": [], "desc": "A"}, {"name": "b", "meta": "deps: a", "deps": ["a"], "desc": "B"}], "errors": []}`; `parse_structure_map("## 1. Reference\n沒讀\n## 2. Current\nc\n## 3. Target\nt\n## 4. Units\nprose only")` → `{"sections": {"參考": "沒讀", "現在": "c", "合我們需要": "t", "拆成的單元": "prose only"}, "units": [], "errors": ["結構圖.md「參考」段落仍含「沒讀」，必須實際讀過才能開工", "結構圖.md / structure_map.md「拆成的單元 / Units」沒有讀到任何標準單元列（格式：`1. <unit> (lang: python | deps: none): responsibility`）"]}`; placeholder text is NOT reported: `parse_structure_map("## 參考\n請填寫一個成熟同類產品的結構拆法\n## 現在\nc\n## 合我們需要\nt\n## 拆成的單元\n1. a (deps: b): A\n2. b (deps: a): B")["errors"]` → `["結構圖.md 單元依賴出現循環（涉及「a」）"]` (cycle node is `exc.args[1][0]` from graphlib); `parse_structure_map("## 參考\nDescribe a well-built peer product's layering\n## 現在\nc\n## 合我們需要\nt\n## 拆成的單元\n1. a (deps: none): A")["errors"]` → `[]`; `parse_structure_map("## 1. Reference\nr\n## 2. Current\nc\n## 3. Target\nt\n## 4. Units\n1. a (deps: x): A\n2. a (deps: none): B")["errors"]` → `["結構圖.md 單元名稱重複：「a」", "結構圖.md 單元「a」依賴未知的單元「x」"]`.

## Dry-run
Input line `"1. `parser` (lang: python | deps: none): parse things"` under `## 4. Units`: `split_h2_sections` → title `"4. Units"`; `match_required_sections` matches keyword `"units"` → `matched["拆成的單元"]`; `parse_units_section` → `parse_unit_line` → regex groups name `parser`, meta `lang: python | deps: none`, desc `parse things`; `parse_meta_deps` splits on `|`, segment ` deps: none` contains `dep` and `:`, rhs `" none"` → token `none` filtered → `deps = []`; `validate_unit_deps` → no errors. Section titles are stored only as keys `參考/現在/合我們需要/拆成的單元` in output `sections`; raw titles are never exposed.

## Requirement Coverage
- 1: find_placeholder_marker
- 2: split_h2_sections
- 3: match_required_sections
- 4: unread_errors
- 5: placeholder_errors, find_placeholder_marker
- 6: parse_units_section, parse_unit_line, parse_meta_deps, parse_structure_map
- 7: validate_unit_deps, duplicate_name_errors, unknown_dep_errors, cycle_errors
- 8: parse_structure_map
