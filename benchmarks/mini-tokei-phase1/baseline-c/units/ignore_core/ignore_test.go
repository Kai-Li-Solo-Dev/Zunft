package ignorecore

import (
	"reflect"
	"testing"
)

func TestParseIgnoreRule(t *testing.T) {
	cases := []struct {
		line string
		want IgnoreRule
		ok   bool
	}{
		{"", IgnoreRule{}, false},
		{"   ", IgnoreRule{}, false},
		{"# comment", IgnoreRule{}, false},
		{`\#hash`, IgnoreRule{Pattern: "#hash"}, true},
		{`\!bang`, IgnoreRule{Pattern: "!bang"}, true},
		{"*.tmp", IgnoreRule{Pattern: "*.tmp"}, true},
		{"*.tmp   ", IgnoreRule{Pattern: "*.tmp"}, true},
		{"!keep.tmp", IgnoreRule{Pattern: "keep.tmp", Negate: true}, true},
		{"build/", IgnoreRule{Pattern: "build", DirOnly: true}, true},
		{"/build", IgnoreRule{Pattern: "build", Anchored: true}, true},
		{"doc/frotz/", IgnoreRule{Pattern: "doc/frotz", DirOnly: true, Anchored: true}, true},
		{"!/a/b/", IgnoreRule{Pattern: "a/b", Negate: true, DirOnly: true, Anchored: true}, true},
		{"/", IgnoreRule{}, false},
		{"!", IgnoreRule{}, false},
	}
	for _, c := range cases {
		got, ok := ParseIgnoreRule(c.line)
		if ok != c.ok || got != c.want {
			t.Errorf("ParseIgnoreRule(%q) = %+v,%v; want %+v,%v", c.line, got, ok, c.want, c.ok)
		}
	}
}

func rule(t *testing.T, line string) IgnoreRule {
	t.Helper()
	r, ok := ParseIgnoreRule(line)
	if !ok {
		t.Fatalf("ParseIgnoreRule(%q) not ok", line)
	}
	return r
}

func TestMatchRule(t *testing.T) {
	cases := []struct {
		line  string
		path  string
		isDir bool
		want  bool
	}{
		{"*.tmp", "a.tmp", false, true},
		{"*.tmp", "deep/dir/a.tmp", false, true},
		{"*.tmp", "a.tmpx", false, false},
		{"*", "x/y", false, true}, // basename match
		{"a?c", "abc", false, true},
		{"[ab].go", "b.go", false, true},
		{"build/", "build", true, true},
		{"build/", "build", false, false}, // dir-only vs file
		{"build/", "x/build", true, true}, // unanchored dir anywhere
		{"/build", "build", false, true},
		{"/build", "x/build", false, false}, // anchored to root
		{"doc/frotz", "doc/frotz", true, true},
		{"doc/frotz", "a/doc/frotz", true, false}, // middle slash anchors
		{"doc/*.txt", "doc/a.txt", false, true},
		{"doc/*.txt", "doc/sub/a.txt", false, false}, // '*' does not cross '/'
		{"**/foo", "a/b/foo", false, true},
		{"**/foo", "foo", false, true},
		{"a/**/b", "a/b", false, true},
		{"a/**/b", "a/x/y/b", false, true},
		{"a/**", "a/x/y", false, true},
		{"./x", "", false, false},
	}
	for _, c := range cases {
		r, ok := ParseIgnoreRule(c.line)
		if !ok {
			t.Fatalf("parse %q", c.line)
		}
		if got := MatchRule(r, c.path, c.isDir); got != c.want {
			t.Errorf("MatchRule(%q, %q, dir=%v) = %v; want %v", c.line, c.path, c.isDir, got, c.want)
		}
	}
}

func TestIsIgnoredLastMatchWins(t *testing.T) {
	rules := ParseIgnoreFile("*.log\n!important.log\n")
	if IsIgnored(rules, "debug.log", false) != true {
		t.Error("debug.log should be ignored")
	}
	if IsIgnored(rules, "important.log", false) != false {
		t.Error("important.log should be re-included")
	}
	rules = ParseIgnoreFile("!important.log\n*.log\n")
	if IsIgnored(rules, "important.log", false) != true {
		t.Error("later *.log should win over earlier negation")
	}
}

func TestIsIgnoredParentDirCannotBeUnignored(t *testing.T) {
	rules := ParseIgnoreFile("build/\n!build/keep.rs\n!keep.rs\n")
	if !IsIgnored(rules, "build/keep.rs", false) {
		t.Error("file under ignored dir must stay ignored despite negation")
	}
	if !IsIgnored(rules, "build/deep/x.rs", false) {
		t.Error("deep file under ignored dir must be ignored")
	}
	if IsIgnored(rules, "src/keep.rs", false) {
		t.Error("src/keep.rs should not be ignored")
	}
	// The classic workaround: ignore contents, not the directory itself.
	rules = ParseIgnoreFile("/build/*\n!/build/keep.rs\n")
	if IsIgnored(rules, "build/keep.rs", false) {
		t.Error("build/* + !build/keep.rs should re-include keep.rs")
	}
	if !IsIgnored(rules, "build/other.rs", false) {
		t.Error("build/other.rs should be ignored")
	}
}

func TestIsIgnoredNormalizesPaths(t *testing.T) {
	rules := ParseIgnoreFile("/out\n")
	for _, p := range []string{"out", "./out", "/out", "out/", `out\x`} {
		if !IsIgnored(rules, p, false) {
			t.Errorf("%q should be ignored", p)
		}
	}
	if IsIgnored(rules, "", false) || IsIgnored(rules, ".", true) {
		t.Error("empty/root path should never be ignored")
	}
}

func TestSeamDryRun(t *testing.T) {
	rules := []IgnoreRule{rule(t, "build/"), rule(t, "*.tmp"), rule(t, "!keep.tmp")}
	paths := []string{"src/main.rs", "build/keep.rs", "keep.tmp", "drop.tmp"}
	want := map[string]bool{"src/main.rs": false, "build/keep.rs": true, "keep.tmp": false, "drop.tmp": true}
	for _, p := range paths {
		if got := IsIgnored(rules, p, false); got != want[p] {
			t.Errorf("IsIgnored(%q) = %v; want %v", p, got, want[p])
		}
	}
	got := FilterPaths(rules, paths)
	if !reflect.DeepEqual(got, []string{"src/main.rs", "keep.tmp"}) {
		t.Errorf("FilterPaths = %v", got)
	}
}
