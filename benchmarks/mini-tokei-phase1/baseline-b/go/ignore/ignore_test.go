package ignore

import (
	"os"
	"path/filepath"
	"reflect"
	"testing"
)

type tc struct {
	path  string
	isDir bool
	want  bool
}

func check(t *testing.T, gi string, cases []tc) {
	t.Helper()
	m := Parse(gi)
	for _, c := range cases {
		if got := m.IsIgnored(c.path, c.isDir); got != c.want {
			t.Errorf("gitignore %q: IsIgnored(%q, dir=%v) = %v, want %v", gi, c.path, c.isDir, got, c.want)
		}
	}
}

func TestCommentsAndBlankLines(t *testing.T) {
	m := Parse("# a comment\n\n   \n*.log\n")
	if len(m.Rules) != 1 {
		t.Fatalf("want 1 rule, got %d: %+v", len(m.Rules), m.Rules)
	}
	check(t, "# *.go\n", []tc{{"main.go", false, false}})
	check(t, `\#notes`+"\n", []tc{{"#notes", false, true}})
}

func TestWildcards(t *testing.T) {
	check(t, "*.log\nfoo?.txt\n[ab].c\n", []tc{
		{"debug.log", false, true},
		{"logs/deep/debug.log", false, true},
		{"debug.log.txt", false, false},
		{"foo1.txt", false, true},
		{"foo12.txt", false, false},
		{"a.c", false, true},
		{"c.c", false, false},
	})
}

func TestStarDoesNotCrossSlash(t *testing.T) {
	check(t, "src/*.js\n", []tc{
		{"src/a.js", false, true},
		{"src/lib/a.js", false, false},
	})
}

func TestDoubleStar(t *testing.T) {
	check(t, "**/tmp\nlogs/**\na/**/z\n", []tc{
		{"tmp", true, true},
		{"x/y/tmp", true, true},
		{"logs/a/b.txt", false, true},
		{"logs", true, false},
		{"a/z", false, true},
		{"a/b/c/z", false, true},
		{"b/a/z", false, false},
	})
}

func TestDirOnly(t *testing.T) {
	check(t, "build/\n", []tc{
		{"build", true, true},
		{"build", false, false}, // a *file* named build is kept
		{"build/out.o", false, true},
		{"sub/build", true, true},
		{"sub/build/x.c", false, true},
	})
}

func TestAnchoring(t *testing.T) {
	check(t, "/root.txt\ndocs/internal\n", []tc{
		{"root.txt", false, true},
		{"sub/root.txt", false, false},
		{"docs/internal", false, true},
		{"docs/internal/a.md", false, true},
		{"x/docs/internal", false, false},
	})
	// unanchored name matches at any depth
	check(t, "secret.txt\n", []tc{
		{"secret.txt", false, true},
		{"a/b/secret.txt", false, true},
	})
}

func TestNegationLastMatchWins(t *testing.T) {
	check(t, "*.log\n!keep.log\n", []tc{
		{"a.log", false, true},
		{"keep.log", false, false},
		{"sub/keep.log", false, false},
	})
	check(t, "!keep.log\n*.log\n", []tc{
		{"keep.log", false, true},
	})
	check(t, "*.txt\n!important.txt\nimportant.txt\n", []tc{
		{"important.txt", false, true},
	})
	check(t, `\!bang`+"\n", []tc{{"!bang", false, true}})
}

func TestCannotReincludeInsideIgnoredDir(t *testing.T) {
	check(t, "build/\n!build/keep.txt\n", []tc{
		{"build/keep.txt", false, true},
	})
	check(t, "/vendor\n!/vendor/x/keep.go\n", []tc{
		{"vendor/x/keep.go", false, true},
	})
	// ignoring the *contents* (not the dir) allows re-inclusion
	check(t, "build/*\n!build/keep.txt\n", []tc{
		{"build/keep.txt", false, false},
		{"build/other.txt", false, true},
	})
	// re-including the directory itself works
	check(t, "build/\n!build/\n", []tc{
		{"build/keep.txt", false, false},
	})
}

func TestTrailingSpacesAndCRLF(t *testing.T) {
	check(t, "*.tmp   \r\nfoo\\ \r\n", []tc{
		{"a.tmp", false, true},
		{"foo ", false, true},
	})
}

func TestInvalidPatternSkipped(t *testing.T) {
	m := Parse("[abc\n*.o\n")
	if len(m.Rules) != 1 {
		t.Fatalf("want only the valid rule, got %+v", m.Rules)
	}
}

func TestFilter(t *testing.T) {
	m := Parse("*.log\nbuild/\n!important.log\n")
	got := m.Filter([]string{"./a.go", "b.log", "build/x.go", "important.log", "src/c.rs"})
	want := []string{"a.go", "important.log", "src/c.rs"}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Filter = %v, want %v", got, want)
	}
}

func TestWalk(t *testing.T) {
	root := t.TempDir()
	write := func(rel, content string) {
		p := filepath.Join(root, filepath.FromSlash(rel))
		if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, []byte(content), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	write(".gitignore", "target/\n*.log\n!keep.log\n/top.txt\n")
	write("main.rs", "")
	write("target/debug/out.rs", "")
	write("target/keep.log", "")
	write("a.log", "")
	write("keep.log", "")
	write("top.txt", "")
	write("sub/top.txt", "")
	write(".git/config", "")
	got, err := Walk(root)
	if err != nil {
		t.Fatal(err)
	}
	want := []string{".gitignore", "keep.log", "main.rs", "sub/top.txt"}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Walk = %v, want %v", got, want)
	}
}
