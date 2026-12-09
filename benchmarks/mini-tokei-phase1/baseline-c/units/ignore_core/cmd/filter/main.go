// Command filter reads newline-separated relative paths on stdin and prints
// the ones not ignored by the given .gitignore file.
//
//	filter -ignore path/to/.gitignore < paths.txt
package main

import (
	"bufio"
	"flag"
	"fmt"
	"os"
	"strings"

	ignorecore "minitokei/ignore_core"
)

func main() {
	ignorePath := flag.String("ignore", ".gitignore", "path to .gitignore file (missing file = no rules)")
	flag.Parse()

	var rules []ignorecore.IgnoreRule
	if data, err := os.ReadFile(*ignorePath); err == nil {
		rules = ignorecore.ParseIgnoreFile(string(data))
	} else if !os.IsNotExist(err) {
		fmt.Fprintln(os.Stderr, "filter:", err)
		os.Exit(1)
	}

	var paths []string
	sc := bufio.NewScanner(os.Stdin)
	for sc.Scan() {
		if p := strings.TrimSpace(sc.Text()); p != "" {
			paths = append(paths, p)
		}
	}
	if err := sc.Err(); err != nil {
		fmt.Fprintln(os.Stderr, "filter:", err)
		os.Exit(1)
	}

	w := bufio.NewWriter(os.Stdout)
	defer w.Flush()
	for _, p := range ignorecore.FilterPaths(rules, paths) {
		fmt.Fprintln(w, p)
	}
}
