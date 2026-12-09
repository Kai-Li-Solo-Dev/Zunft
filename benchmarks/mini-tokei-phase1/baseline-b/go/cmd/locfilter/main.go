// Command locfilter prints every non-ignored file under a directory, one
// slash-separated relative path per line, honouring the root .gitignore.
//
// Usage: locfilter [root]   (root defaults to ".")
package main

import (
	"bufio"
	"fmt"
	"os"

	"minitokei/filter/ignore"
)

func main() {
	root := "."
	if len(os.Args) > 2 {
		fmt.Fprintln(os.Stderr, "usage: locfilter [root]")
		os.Exit(2)
	}
	if len(os.Args) == 2 {
		root = os.Args[1]
	}
	files, err := ignore.Walk(root)
	if err != nil {
		fmt.Fprintln(os.Stderr, "locfilter:", err)
		os.Exit(1)
	}
	w := bufio.NewWriter(os.Stdout)
	defer w.Flush()
	for _, f := range files {
		fmt.Fprintln(w, f)
	}
}
