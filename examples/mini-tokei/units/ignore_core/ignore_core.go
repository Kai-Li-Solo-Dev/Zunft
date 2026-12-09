package main

import (
	"path"
	"strings"
)

type IgnoreRule struct {
	Pattern  string
	Negated  bool
	DirOnly  bool
	Anchored bool
	Valid    bool
}

func ParseIgnoreRule(line string) IgnoreRule {
	s := strings.TrimSpace(line)
	if s == "" || strings.HasPrefix(s, "#") {
		return IgnoreRule{}
	}

	var rule IgnoreRule

	if strings.HasPrefix(s, "!") {
		rule.Negated = true
		s = strings.TrimPrefix(s, "!")
	}

	if strings.HasSuffix(s, "/") {
		rule.DirOnly = true
		s = strings.TrimSuffix(s, "/")
	}

	if strings.Contains(s, "/") {
		rule.Anchored = true
		s = strings.TrimPrefix(s, "/")
	}

	if s == "" {
		return IgnoreRule{}
	}

	rule.Pattern = s
	rule.Valid = true
	return rule
}

func MatchRule(rule IgnoreRule, relPath string, isDir bool) bool {
	relPath = strings.Trim(relPath, "/")
	if !rule.Valid || (rule.DirOnly && !isDir) {
		return false
	}
	if rule.Anchored {
		ok, err := path.Match(rule.Pattern, relPath)
		return err == nil && ok
	}
	ok, err := path.Match(rule.Pattern, path.Base(relPath))
	return err == nil && ok
}

func IsIgnored(rules []IgnoreRule, relPath string, isDir bool) bool {
	p := strings.Trim(relPath, "/")
	var segs []string
	if p != "" {
		segs = strings.Split(p, "/")
	}
	for i := 0; i < len(segs)-1; i++ {
		prefix := strings.Join(segs[:i+1], "/")
		ignored := false
		for _, r := range rules {
			if MatchRule(r, prefix, true) {
				ignored = !r.Negated
			}
		}
		if ignored {
			return true
		}
	}
	ignored := false
	for _, r := range rules {
		if MatchRule(r, p, isDir) {
			ignored = !r.Negated
		}
	}
	return ignored
}
