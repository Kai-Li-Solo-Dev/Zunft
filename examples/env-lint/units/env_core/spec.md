# env_core Specification

## Goal
- Provide the pure Go core for `env-lint`, a lightweight `.env` configuration validator modeled after `dotenv-linter`.

## Requirements
1. **`ParseEnvKey(line string) string`**: Trim whitespace from `line`. If empty or starts with `#`, return `""`. Find the first `=`; if not found or key before `=` is empty after trimming, return `""`. Return the trimmed key string.
2. **`FindDuplicateKeys(lines []string) []string`**: Parse every line with `ParseEnvKey`, ignoring `""`. Count occurrences of each key. Return a sorted slice (`sort.Strings`) of keys that appear more than once; return empty slice `[]string{}` (non-nil) when there are no duplicates.
3. **`FindMissingKeys(envLines []string, exampleLines []string) []string`**: Collect all non-empty keys from `envLines` into a set. Collect all unique non-empty keys from `exampleLines` that are not in the `envLines` set. Return them sorted alphabetically as a non-nil `[]string{}`.

## Scope & Boundaries
- Pure Go standard library only (`sort`, `strings`).
- Zero disk I/O, zero network calls.
