# env_core Design

## Functions

### ParseEnvKey
- 拿到：`line string` (a single line from .env file)
- 交出：`string` (the parsed key, or empty string if invalid)
- 要做的事：Set `s := strings.TrimSpace(line)`; if `s == ""` or `strings.HasPrefix(s, "#")`, return `""`; split via `key, _, ok := strings.Cut(s, "=")`; if `!ok`, return `""`; return `strings.TrimSpace(key)`.
- 例子：
  - `"API_KEY=abc123"` -> `"API_KEY"`
  - `"  # comment"` -> `""`
  - `"=value"` -> `""`
  - `"KEY="` -> `"KEY"`
  - `"   KEY   = VALUE  "` -> `"KEY"`

### FindDuplicateKeys
- 拿到：`lines []string` (list of lines from .env file)
- 交出：`[]string` (sorted list of duplicate keys, empty slice if none)
- 要做的事：Parse each line with `ParseEnvKey`; ignore empty results; count occurrences of each key; collect keys appearing >1 time; sort keys alphabetically; return sorted slice (empty slice `[]string{}` if no duplicates).
- 例子：
  - `["A=1", "B=2", "A=3"]` -> `["A"]`
  - `["A=1", "B=2", "C=3"]` -> `[]`
  - `["A=1", "A=2", "A=3"]` -> `["A"]`
  - `["=1", "# comment", "A=2"]` -> `[]`

### FindMissingKeys
- 拿到：`envLines []string` (lines from .env file), `exampleLines []string` (lines from .env.example file)
- 交出：`[]string` (sorted list of missing keys, empty slice if none)
- 要做的事：Build `present := make(map[string]bool)` from `envLines` using `ParseEnvKey`; build `seen := make(map[string]bool)` and `missing := []string{}` by looping over `exampleLines`: set `k := ParseEnvKey(line)`; if `k == "" && !strings.Contains(line, "=")` set `k = ParseEnvKey(line + "=")`; if `k != "" && !present[k] && !seen[k]` set `seen[k] = true` and `missing = append(missing, k)`; call `sort.Strings(missing)`; return `missing`.
- 例子：
  - `envLines=["A=1", "B=2"]`, `exampleLines=["A", "B", "C"]` -> `["C"]`
  - `envLines=["A=1", "B=2"]`, `exampleLines=["A", "B"]` -> `[]`
  - `envLines=["A=1", "B=2"]`, `exampleLines=["C", "D"]` -> `["C", "D"]`
  - `envLines=["=1", "# comment"]`, `exampleLines=["A", "B"]` -> `["A", "B"]`
