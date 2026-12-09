// Package ignorecore implements a pure-stdlib subset of Git's .gitignore
// matching semantics.
//
// Supported:
//   - blank lines and '#' comments (use "\#" for a literal leading '#')
//   - '!' negation (use "\!" for a literal leading '!'), last match wins
//   - wildcards '*', '?', '[...]' (never crossing '/'), plus '**' segments
//   - trailing '/' => rule matches directories only
//   - a leading or middle '/' anchors the pattern to the root; otherwise the
//     pattern matches the basename at any depth
//   - Git's parent-directory rule: once a directory is ignored, nothing
//     inside it can be re-included by a later '!' rule
package ignorecore

import (
	"path"
	"strings"
)

// IgnoreRule is one parsed .gitignore line.
type IgnoreRule struct {
	Pattern  string // glob, with leading '/', trailing '/' and '!' stripped
	Negate   bool   // line started with '!'
	DirOnly  bool   // line ended with '/'
	Anchored bool   // pattern contained a leading or middle '/'
}

// ParseIgnoreRule parses one .gitignore line. ok is false for blank lines,
// comments, and lines that reduce to an empty pattern.
func ParseIgnoreRule(line string) (rule IgnoreRule, ok bool) {
	line = strings.TrimRight(line, "\r\n")
	line = trimTrailingSpaces(line)
	if line == "" || strings.HasPrefix(line, "#") {
		return IgnoreRule{}, false
	}
	switch {
	case strings.HasPrefix(line, "!"):
		rule.Negate = true
		line = line[1:]
	case strings.HasPrefix(line, `\!`), strings.HasPrefix(line, `\#`):
		line = line[1:]
	}
	if strings.HasSuffix(line, "/") {
		rule.DirOnly = true
		line = strings.TrimRight(line, "/")
	}
	if strings.Contains(line, "/") {
		rule.Anchored = true
		line = strings.TrimLeft(line, "/")
	}
	if line == "" {
		return IgnoreRule{}, false
	}
	rule.Pattern = line
	return rule, true
}

// ParseIgnoreFile parses the full contents of a .gitignore file, in order.
func ParseIgnoreFile(content string) []IgnoreRule {
	var rules []IgnoreRule
	for _, line := range strings.Split(content, "\n") {
		if r, ok := ParseIgnoreRule(line); ok {
			rules = append(rules, r)
		}
	}
	return rules
}

// MatchRule reports whether rule's pattern matches relPath (a '/'-separated
// path relative to the .gitignore root). It ignores rule.Negate; the caller
// decides what a match means. It does not consider parent directories.
func MatchRule(rule IgnoreRule, relPath string, isDir bool) bool {
	relPath = normalize(relPath)
	if relPath == "" {
		return false
	}
	if rule.DirOnly && !isDir {
		return false
	}
	if rule.Anchored {
		return matchSegments(strings.Split(rule.Pattern, "/"), strings.Split(relPath, "/"))
	}
	ok, err := path.Match(rule.Pattern, path.Base(relPath))
	return err == nil && ok
}

// IsIgnored reports whether relPath is ignored by rules. Ancestor directories
// are checked first: if any ancestor is ignored, relPath is ignored and no
// negation can re-include it.
func IsIgnored(rules []IgnoreRule, relPath string, isDir bool) bool {
	relPath = normalize(relPath)
	if relPath == "" {
		return false
	}
	parts := strings.Split(relPath, "/")
	for i := 1; i < len(parts); i++ {
		if lastMatch(rules, strings.Join(parts[:i], "/"), true) {
			return true
		}
	}
	return lastMatch(rules, relPath, isDir)
}

// FilterPaths returns the paths not ignored by rules, preserving order.
// A path ending in '/' is treated as a directory.
func FilterPaths(rules []IgnoreRule, paths []string) []string {
	kept := make([]string, 0, len(paths))
	for _, p := range paths {
		if !IsIgnored(rules, p, strings.HasSuffix(p, "/")) {
			kept = append(kept, p)
		}
	}
	return kept
}

// lastMatch evaluates rules top to bottom; the last matching rule decides.
func lastMatch(rules []IgnoreRule, relPath string, isDir bool) bool {
	ignored := false
	for _, r := range rules {
		if MatchRule(r, relPath, isDir) {
			ignored = !r.Negate
		}
	}
	return ignored
}

func normalize(p string) string {
	p = strings.ReplaceAll(p, `\`, "/")
	p = strings.TrimSuffix(p, "/")
	if p == "" {
		return ""
	}
	p = path.Clean(p)
	p = strings.TrimPrefix(p, "./")
	p = strings.TrimLeft(p, "/")
	if p == "." {
		return ""
	}
	return p
}

// trimTrailingSpaces removes trailing spaces unless escaped with '\'.
func trimTrailingSpaces(s string) string {
	for strings.HasSuffix(s, " ") && !strings.HasSuffix(s, `\ `) {
		s = s[:len(s)-1]
	}
	if strings.HasSuffix(s, `\ `) {
		s = s[:len(s)-2] + " "
	}
	return s
}

// matchSegments matches pattern segments against path segments. A "**"
// segment matches zero or more whole path segments.
func matchSegments(pat, segs []string) bool {
	if len(pat) == 0 {
		return len(segs) == 0
	}
	if pat[0] == "**" {
		for i := 0; i <= len(segs); i++ {
			if matchSegments(pat[1:], segs[i:]) {
				return true
			}
		}
		return false
	}
	if len(segs) == 0 {
		return false
	}
	ok, err := path.Match(pat[0], segs[0])
	if err != nil || !ok {
		return false
	}
	return matchSegments(pat[1:], segs[1:])
}
