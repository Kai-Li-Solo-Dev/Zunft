package main

import "testing"

func TestIgnoreCoreRulesAndParentDirInvariant(t *testing.T) {
	lines := []string{
		"# comment",
		"   ",
		"build/",
		"!build/keep.rs",
		"*.tmp",
		"!keep.tmp",
		"/root_only.txt",
	}
	var rules []IgnoreRule
	for _, l := range lines {
		if r := ParseIgnoreRule(l); r.Valid {
			rules = append(rules, r)
		}
	}
	if len(rules) != 5 {
		t.Fatalf("expected 5 valid rules, got %d", len(rules))
	}
	// Parent dir ignored -> child cannot be un-ignored (Git invariant)
	if !IsIgnored(rules, "build/keep.rs", false) {
		t.Fatalf("expected build/keep.rs to remain ignored")
	}
	// Negation works when parent dir is NOT ignored
	if IsIgnored(rules, "keep.tmp", false) {
		t.Fatalf("expected keep.tmp to be un-ignored")
	}
	if !IsIgnored(rules, "drop.tmp", false) {
		t.Fatalf("expected drop.tmp to be ignored")
	}
	// Anchored rule only matches at root
	if !IsIgnored(rules, "root_only.txt", false) {
		t.Fatalf("expected root_only.txt to be ignored")
	}
	if IsIgnored(rules, "sub/root_only.txt", false) {
		t.Fatalf("expected sub/root_only.txt not to be ignored")
	}
}
