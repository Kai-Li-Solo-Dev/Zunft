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
