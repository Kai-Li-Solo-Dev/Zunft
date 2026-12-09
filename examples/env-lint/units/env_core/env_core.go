package env_core


import (
	"sort"
	"strings"
)
// No shared types needed for this unit

func ParseEnvKey(line string) string {
	s := strings.TrimSpace(line)
	if s == "" || strings.HasPrefix(s, "#") {
		return ""
	}
	key, _, ok := strings.Cut(s, "=")
	if !ok {
		return ""
	}
	return strings.TrimSpace(key)
}

func FindDuplicateKeys(lines []string) []string {
	counts := make(map[string]int)
	for _, line := range lines {
		key := ParseEnvKey(line)
		if key == "" {
			continue
		}
		counts[key]++
	}
	duplicates := []string{}
	for key, count := range counts {
		if count > 1 {
			duplicates = append(duplicates, key)
		}
	}
	sort.Strings(duplicates)
	return duplicates
}

func FindMissingKeys(envLines []string, exampleLines []string) []string {
	present := make(map[string]bool)
	for _, line := range envLines {
		present[ParseEnvKey(line)] = true
	}
	seen := make(map[string]bool)
	missing := []string{}
	for _, line := range exampleLines {
		k := ParseEnvKey(line)
		if k == "" && !strings.Contains(line, "=") {
			k = ParseEnvKey(line + "=")
		}
		if k != "" && !present[k] && !seen[k] {
			seen[k] = true
			missing = append(missing, k)
		}
	}
	sort.Strings(missing)
	return missing
}
