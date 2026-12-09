package main

import (
	"encoding/json"
	"io"
	"os"
)

type filterInput struct {
	Rules []string `json:"rules"`
	Paths []string `json:"paths"`
}

func main() {
	raw, err := io.ReadAll(os.Stdin)
	if err != nil {
		os.Exit(1)
	}
	var inp filterInput
	if err := json.Unmarshal(raw, &inp); err != nil {
		os.Exit(1)
	}
	var rules []IgnoreRule
	for _, line := range inp.Rules {
		if r := ParseIgnoreRule(line); r.Valid {
			rules = append(rules, r)
		}
	}
	kept := []string{}
	for _, p := range inp.Paths {
		if !IsIgnored(rules, p, false) {
			kept = append(kept, p)
		}
	}
	out, _ := json.Marshal(kept)
	os.Stdout.Write(out)
}
