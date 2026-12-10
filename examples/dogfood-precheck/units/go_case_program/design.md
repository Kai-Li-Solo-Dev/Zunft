# go_case_program Design

Builds the Go test program text (`main.go`) for one function and its cases. It is pure text building with `re` only. Nothing is run and no files are touched.

Data flow (dry run, see `go_program` examples):
`types_txt` → `split_types` (uses `top_kind`, `clean_spec`) → (type lines, import specs).
`body` = type lines joined by `"\n"` + `"\n"` + front + `"\n"` + code.
The kept specs come from `keep_spec` (uses `spec_name`). The added standard packages come from `missing_std` (uses `spec_path`).
`import_block` dedupes the specs and writes the import text. `case_block` writes one block per case. `go_program` joins the non-empty parts.

All strings in examples are Python literals. Inside the two Go `Printf` format strings, `\\t` and `\\n` mean the two characters backslash+t and backslash+n, which are Go escapes and not real tab or newline characters.

### clean_spec
- 拿到：raw: str
- 交出：str (the spec as written, e.g. `m "math"`, or `""` when there is no quoted path)
- 要做的事：`raw` is the text of one import spec; it may have leading or trailing spaces, a trailing `//` comment, or be empty or just `)`. Use one regex search instead of manual comment splitting: `m = re.search(r'(?:[\w.]+\s*)?"[^"]*"', raw)`; the optional name part `[\w.]+` covers normal names, `_` and `.`; return `m.group(0)` when `m` is not None, otherwise return `""`; the `//` comment after the closing quote is therefore never part of the result; do not change spacing inside the match.
- 例子：clean_spec('"math"') == '"math"'; clean_spec('m "math" // fast') == 'm "math"'; clean_spec('  _ "embed"') == '_ "embed"'; clean_spec('. "fmt"') == '. "fmt"'; clean_spec('') == ''; clean_spec(')') == ''

### top_kind
- 拿到：s: str
- 交出：str, one of "package", "open", "import", "type"
- 要做的事：`s` is one line of types_txt that is already stripped. Use a fixed ordered list of (pattern, kind) pairs instead of an if/elif chain: `[(r'package\s', "package"), (r'import\s*\(', "open"), (r'import\s', "import")]`; loop over the list in that order and return `kind` for the first pair where `re.match(pattern, s)` is not None; if none matches, return "type".
- 例子：top_kind('package lib') == 'package'; top_kind('import (') == 'open'; top_kind('import(') == 'open'; top_kind('import "fmt"') == 'import'; top_kind('import m "math"') == 'import'; top_kind('type A struct {') == 'type'; top_kind('importer := 1') == 'type'; top_kind('') == 'type'

### split_types
- 拿到：types_txt: str
- 交出：tuple[list[str], list[str]] = (type lines kept as written in order, import specs in order of appearance without comments)
- 要做的事：`types_txt` may be "". Use a lookup dict of target lists instead of one `if` per kind. Start with `types = []`, `specs = []`, `in_block = False`, and `buckets = {"import": specs, "type": types}`, created once before the loop. Loop over `types_txt.split("\n")` as `line`, with `s = line.strip()`. If `in_block`: set `in_block = not s.startswith(")")`; append `clean_spec(s)` to `specs` (a `)` line or blank line gives `""`); then `continue`. Otherwise: set `kind = top_kind(s)`; set `in_block = kind == "open"`; set `values = {"import": clean_spec(s[6:]), "type": line}`, where `s[6:]` is the text after the word `import` and `line` is the original unstripped line. If `kind in buckets`, run `buckets[kind].append(values[kind])`. Kinds "package" and "open" are not in `buckets`, so those lines are dropped; the program is `package main`. After the loop, return `(types, list(filter(None, specs)))`. Use `filter(None, ...)` rather than a comprehension with `if`; it removes empty specs from blank lines and `)` lines. The function has no other branches.
- 例子：split_types('package lib\nimport (\n\tm "math"\n\n\t"strings" // text\n)\nimport "sort"\ntype Pair struct{ A int }') == (['type Pair struct{ A int }'], ['m "math"', '"strings"', '"sort"']); split_types('') == ([''], []); split_types('type A int\n\ntype B int') == (['type A int', '', 'type B int'], []); split_types('import (\n\t_ "embed"\n\t. "fmt"\n)') == ([], ['_ "embed"', '. "fmt"'])

### spec_name
- 拿到：spec: str
- 交出：str (the name the code uses for the import)
- 要做的事：`spec` is a cleaned spec such as `m "math"` or `"math/rand"`. Use one regex match instead of token-count branches: `m = re.match(r'([\w.]*)\s*"([^"]*)"', spec)`; return `m.group(1) or m.group(2).split("/")[-1]`; so an explicit name wins (including `_` and `.`), and without a name the last path element is used.
- 例子：spec_name('m "math"') == 'm'; spec_name('"math/rand"') == 'rand'; spec_name('"fmt"') == 'fmt'; spec_name('_ "embed"') == '_'; spec_name('. "fmt"') == '.'

### spec_path
- 拿到：spec: str
- 交出：str (the path between the quotes, without quotes)
- 要做的事：`spec` is a cleaned spec. Return `re.search(r'"([^"]*)"', spec).group(1)`.
- 例子：spec_path('"math/rand"') == 'math/rand'; spec_path('m "math"') == 'math'; spec_path('_ "embed"') == 'embed'

### keep_spec
- 拿到：spec: str, body: str
- 交出：bool (True when the import must stay in the program)
- 要做的事：`spec` is a cleaned spec. `name = spec_name(spec)`; return `name in ("_", ".") or re.search(r"\b" + re.escape(name) + r"\.", body) is not None`; `_` (side-effect import) and `.` (dot import) are always kept; any other spec is kept only if `<name>.` appears as a whole word in body.
- 例子：keep_spec('m "math"', 'x := m.Sqrt(2)') is True; keep_spec('"math/rand"', 'n := rand.Intn(3)') is True; keep_spec('"strings"', 'x := 1') is False; keep_spec('"sort"', 'mysort.X()') is False; keep_spec('_ "embed"', '') is True; keep_spec('. "fmt"', '') is True; keep_spec('"os"', '') is False

### missing_std
- 拿到：body: str, kept: list[str]
- 交出：list[str] (quoted standard package specs to add, e.g. `['"strings"']`, in fixed order)
- 要做的事：`kept` is the list of kept specs from types_txt and may be empty. Use a set of paths and one comprehension instead of nested loops: `paths = {spec_path(s) for s in kept}`; loop over the fixed tuple `("sort", "strings", "strconv", "math", "regexp", "slices", "maps")` in this order and return `['"' + p + '"' for p in that tuple if p not in paths and re.search(r"\b" + p + r"\.", body)]`.
- 例子：missing_std('strings.ToUpper(s) + strconv.Itoa(n)', []) == ['"strings"', '"strconv"']; missing_std('strings.ToUpper(s) + strconv.Itoa(n)', ['s "strings"']) == ['"strconv"']; missing_std('math.Sqrt(2)', ['m "math"']) == []; missing_std('maps.Keys(x); sort.Ints(a)', []) == ['"sort"', '"maps"']; missing_std('', []) == []

### import_block
- 拿到：specs: list[str]
- 交出：str (the import block text)
- 要做的事：`specs` holds all specs in final order — `"fmt"`, `"reflect"`, kept specs, added std specs — and may contain duplicates. Dedupe with `uniq = list(dict.fromkeys(specs))` instead of a manual seen-set loop, so the first place wins on exact-text duplicates; return `"import (\n" + "\n".join("\t" + s for s in uniq) + "\n)"`.
- 例子：import_block(['"fmt"', '"reflect"']) == 'import (\n\t"fmt"\n\t"reflect"\n)'; import_block(['"fmt"', '"reflect"', '"fmt"', 'm "math"']) == 'import (\n\t"fmt"\n\t"reflect"\n\tm "math"\n)'

### case_block
- 拿到：name: str, idx: int, case: dict
- 交出：str (one Go case block, 11 lines joined by "\n", no trailing newline)
- 要做的事：`idx` is the 1-based case number. `case` has keys `參數` (list of Go expression strings or JSON values, may be empty) and `預期` (Go expression string or value). `args = ", ".join(str(a) for a in case["參數"])`; `want = str(case["預期"])`; `n = str(idx)`; build a fixed list of 11 lines by string concatenation (do NOT use `%` formatting or f-strings, because the text has `%v` and `{`). The lines as Python literals are: `"\tfunc() {"`, `"\t\tdefer func() {"`, `"\t\t\tif r := recover(); r != nil {"`, `'\t\t\t\tfmt.Printf("JUDGE1\\t' + n + '\\tfalse\\tpanicked: %v\\n", r)'`, `"\t\t\t}"`, `"\t\t}()"`, `"\t\tgot := " + name + "(" + args + ")"`, `"\t\twant := " + want`, `"\t\tok := reflect.DeepEqual(got, want)"`, `'\t\tfmt.Printf("JUDGE1\\t' + n + '\\t%v\\t%#v\\n", ok, got)'`, `"\t}()"`. Return `"\n".join(lines)`. Leading `\t` is a real tab; the `\\t`/`\\n` inside Printf are backslash+letter. The output format `JUDGE1<TAB>number<TAB>true|false<TAB>shown value` must not change.
- 例子：case_block('Add', 1, {'參數': ['1', 2], '預期': '3'}) == '\tfunc() {\n\t\tdefer func() {\n\t\t\tif r := recover(); r != nil {\n\t\t\t\tfmt.Printf("JUDGE1\\t1\\tfalse\\tpanicked: %v\\n", r)\n\t\t\t}\n\t\t}()\n\t\tgot := Add(1, 2)\n\t\twant := 3\n\t\tok := reflect.DeepEqual(got, want)\n\t\tfmt.Printf("JUDGE1\\t1\\t%v\\t%#v\\n", ok, got)\n\t}()'; case_block('Now', 2, {'參數': [], '預期': '"x"'}) == '\tfunc() {\n\t\tdefer func() {\n\t\t\tif r := recover(); r != nil {\n\t\t\t\tfmt.Printf("JUDGE1\\t2\\tfalse\\tpanicked: %v\\n", r)\n\t\t\t}\n\t\t}()\n\t\tgot := Now()\n\t\twant := "x"\n\t\tok := reflect.DeepEqual(got, want)\n\t\tfmt.Printf("JUDGE1\\t2\\t%v\\t%#v\\n", ok, got)\n\t}()'

### go_program
- 拿到：name: str, types_txt: str, front: str, code: str, cases: list[dict]
- 交出：str (full `main.go` text ending with one "\n")
- 要做的事：`types_txt`, `front` and `code` may be ""; `cases` may be empty and each case has `參數` and `預期`. `types, specs = split_types(types_txt)`; `type_text = "\n".join(types)`; `body = type_text + "\n" + front + "\n" + code`; `kept = [s for s in specs if keep_spec(s, body)]`, which keeps exactly the used imports so Go sees no unused or missing import; `imports = import_block(['"fmt"', '"reflect"'] + kept + missing_std(body, kept))`, where `fmt` and `reflect` are always first because the case blocks use them; `blocks = [case_block(name, i, c) for i, c in enumerate(cases, 1)]`; `main = "func main() {\n" + "\n".join(blocks) + "\n}"`; use a fixed list of parts instead of separate ifs: `parts = ["package main", imports, type_text.strip(), front.strip(), code.strip(), main]`; return `"\n\n".join(p for p in parts if p) + "\n"`, which skips empty parts. A panic in one case is caught by that case's `recover` block, so later cases still run.
- 例子：go_program('F', '', '', '', []) == 'package main\n\nimport (\n\t"fmt"\n\t"reflect"\n)\n\nfunc main() {\n\n}\n'; go_program('Double', '', '', 'func Double(n int) int {\n\treturn n * 2\n}', [{'參數': ['2'], '預期': '4'}]) == 'package main\n\nimport (\n\t"fmt"\n\t"reflect"\n)\n\nfunc Double(n int) int {\n\treturn n * 2\n}\n\nfunc main() {\n\tfunc() {\n\t\tdefer func() {\n\t\t\tif r := recover(); r != nil {\n\t\t\t\tfmt.Printf("JUDGE1\\t1\\tfalse\\tpanicked: %v\\n", r)\n\t\t\t}\n\t\t}()\n\t\tgot := Double(2)\n\t\twant := 4\n\t\tok := reflect.DeepEqual(got, want)\n\t\tfmt.Printf("JUDGE1\\t1\\t%v\\t%#v\\n", ok, got)\n\t}()\n}\n'; go_program('Root', 'package lib\nimport m "math"\nimport "os"\ntype Num = float64', '', 'func Root(x Num) Num { return m.Sqrt(x) + Num(len(strings.Fields("a"))) }', []) == 'package main\n\nimport (\n\t"fmt"\n\t"reflect"\n\tm "math"\n\t"strings"\n)\n\ntype Num = float64\n\nfunc Root(x Num) Num { return m.Sqrt(x) + Num(len(strings.Fields("a"))) }\n\nfunc main() {\n\n}\n'

## Requirement Coverage
- 1: go_program
- 2: go_program, keep_spec, missing_std, import_block
- 3: split_types, top_kind, clean_spec
- 4: spec_name, keep_spec, go_program
- 5: missing_std, spec_path
- 6: import_block, go_program
- 7: case_block, go_program
- 8: go_program
