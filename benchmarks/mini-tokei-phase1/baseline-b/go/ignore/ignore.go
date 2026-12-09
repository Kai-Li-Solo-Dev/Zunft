// Package ignore implements .gitignore-style path filtering using only the
// Go standard library.
//
// Supported syntax:
//   - blank lines and lines starting with '#' are ignored ("\#" escapes a literal '#')
//   - '*' matches anything except '/', '?' matches one non-'/' character,
//     "[...]" character classes ("[!...]" negates), "**" in leading "**/",
//     trailing "/**" and middle "/**/" positions
//   - a trailing '/' makes the pattern match directories only
//   - a leading or middle '/' anchors the pattern to the .gitignore root;
//     patterns without such a slash match a name at any depth
//   - a leading '!' negates the pattern ("\!" escapes a literal '!');
//     the last matching rule wins
//   - Git's rule: a path inside an ignored directory is ignored even if a
//     later negation pattern would match the path itself
//
// All paths passed to the matcher are slash-separated and relative to the
// directory containing the .gitignore file (e.g. "src/main.rs").
package ignore

import (
	"bufio"
	"io/fs"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
)

// Rule is one compiled .gitignore pattern.
type Rule struct {
	Pattern  string // the original line (trimmed)
	Negate   bool   // leading '!'
	DirOnly  bool   // trailing '/'
	Anchored bool   // contains a leading or middle '/'
	re       *regexp.Regexp
}

// Matcher holds an ordered list of rules from a single .gitignore file.
type Matcher struct {
	Rules []Rule
}

// Parse compiles the contents of a .gitignore file. Invalid patterns
// (e.g. an unterminated character class) are skipped, like Git does.
func Parse(content string) *Matcher {
	m := &Matcher{}
	sc := bufio.NewScanner(strings.NewReader(content))
	for sc.Scan() {
		if r, ok := ParseLine(sc.Text()); ok {
			m.Rules = append(m.Rules, r)
		}
	}
	return m
}

// ParseLine compiles a single .gitignore line. ok is false for blank lines,
// comments and invalid patterns.
func ParseLine(line string) (r Rule, ok bool) {
	line = strings.TrimSuffix(line, "\r")
	line = trimTrailingSpaces(line)
	if line == "" || strings.HasPrefix(line, "#") {
		return Rule{}, false
	}
	r.Pattern = line
	p := line
	switch {
	case strings.HasPrefix(p, "!"):
		r.Negate = true
		p = p[1:]
	case strings.HasPrefix(p, `\!`), strings.HasPrefix(p, `\#`):
		p = p[1:]
	}
	if strings.HasSuffix(p, "/") {
		r.DirOnly = true
		p = strings.TrimRight(p, "/")
	}
	if p == "" {
		return Rule{}, false
	}
	if strings.Contains(p, "/") {
		r.Anchored = true
		p = strings.TrimPrefix(p, "/")
	}
	re, err := compileGlob(p)
	if err != nil {
		return Rule{}, false
	}
	r.re = re
	return r, true
}

// trimTrailingSpaces removes unescaped trailing spaces.
func trimTrailingSpaces(s string) string {
	for strings.HasSuffix(s, " ") && !strings.HasSuffix(s, `\ `) {
		s = s[:len(s)-1]
	}
	return s
}

// compileGlob converts a gitignore glob into an anchored regular expression
// matched against a slash-separated relative path.
func compileGlob(p string) (*regexp.Regexp, error) {
	var b strings.Builder
	b.WriteString("^")
	for i := 0; i < len(p); {
		switch {
		case strings.HasPrefix(p[i:], "**/") && (i == 0 || p[i-1] == '/'):
			b.WriteString("(?:.*/)?")
			i += 3
		case p[i:] == "**" && (i == 0 || p[i-1] == '/'):
			b.WriteString(".*")
			i += 2
		case p[i] == '*':
			b.WriteString("[^/]*")
			i++
		case p[i] == '?':
			b.WriteString("[^/]")
			i++
		case p[i] == '[':
			end := strings.IndexByte(p[i+1:], ']')
			if end < 0 {
				return nil, errInvalid
			}
			// allow "[]abc]" style: a ']' right after '[' or '[!' is literal
			body := p[i+1 : i+1+end]
			if body == "" || body == "!" {
				next := strings.IndexByte(p[i+2+end:], ']')
				if next < 0 {
					return nil, errInvalid
				}
				body = p[i+1 : i+2+end+next]
				end = end + 1 + next
			}
			b.WriteString("[")
			if strings.HasPrefix(body, "!") || strings.HasPrefix(body, "^") {
				b.WriteString("^/")
				body = body[1:]
			}
			b.WriteString(strings.NewReplacer(`\`, `\\`, "[", `\[`, "]", `\]`).Replace(body))
			b.WriteString("]")
			i += end + 2
		case p[i] == '\\' && i+1 < len(p):
			b.WriteString(regexp.QuoteMeta(p[i+1 : i+2]))
			i += 2
		default:
			b.WriteString(regexp.QuoteMeta(p[i : i+1]))
			i++
		}
	}
	b.WriteString("$")
	return regexp.Compile(b.String())
}

type invalidPattern struct{}

func (invalidPattern) Error() string { return "invalid gitignore pattern" }

var errInvalid error = invalidPattern{}

// matches reports whether this rule (ignoring negation) applies to relPath.
func (r *Rule) matches(relPath string, isDir bool) bool {
	if r.DirOnly && !isDir {
		return false
	}
	if r.Anchored {
		return r.re.MatchString(relPath)
	}
	return r.re.MatchString(path.Base(relPath))
}

// Match evaluates the rules against relPath alone (no parent-directory
// check), returning true if the last matching rule is a non-negated one.
func (m *Matcher) Match(relPath string, isDir bool) bool {
	relPath = clean(relPath)
	ignored := false
	for i := range m.Rules {
		if m.Rules[i].matches(relPath, isDir) {
			ignored = !m.Rules[i].Negate
		}
	}
	return ignored
}

// IsIgnored reports whether relPath is ignored, applying Git's rule that a
// path inside an ignored directory stays ignored regardless of negations.
func (m *Matcher) IsIgnored(relPath string, isDir bool) bool {
	relPath = clean(relPath)
	parts := strings.Split(relPath, "/")
	for i := 1; i < len(parts); i++ {
		if m.Match(strings.Join(parts[:i], "/"), true) {
			return true
		}
	}
	return m.Match(relPath, isDir)
}

// Filter returns the file paths (slash-separated, relative) that are not
// ignored, preserving input order. Every path is treated as a file; its
// ancestors are treated as directories.
func (m *Matcher) Filter(files []string) []string {
	out := make([]string, 0, len(files))
	for _, f := range files {
		if !m.IsIgnored(f, false) {
			out = append(out, clean(f))
		}
	}
	return out
}

func clean(p string) string {
	p = filepath.ToSlash(p)
	p = strings.TrimPrefix(p, "./")
	return strings.Trim(p, "/")
}

// Walk lists every regular file under root that is not ignored by
// root/.gitignore (if present). The ".git" directory is always skipped and
// ignored directories are not descended into. Paths are returned
// slash-separated, relative to root, sorted lexicographically.
func Walk(root string) ([]string, error) {
	m := &Matcher{}
	if data, err := os.ReadFile(filepath.Join(root, ".gitignore")); err == nil {
		m = Parse(string(data))
	} else if !os.IsNotExist(err) {
		return nil, err
	}
	var files []string
	err := filepath.WalkDir(root, func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		rel, err := filepath.Rel(root, p)
		if err != nil {
			return err
		}
		if rel == "." {
			return nil
		}
		rel = filepath.ToSlash(rel)
		if d.IsDir() {
			if d.Name() == ".git" || m.Match(rel, true) {
				return fs.SkipDir
			}
			return nil
		}
		if !d.Type().IsRegular() {
			return nil
		}
		// ancestors were already checked while descending
		if !m.Match(rel, false) {
			files = append(files, rel)
		}
		return nil
	})
	if err != nil {
		return nil, err
	}
	sort.Strings(files)
	return files, nil
}
