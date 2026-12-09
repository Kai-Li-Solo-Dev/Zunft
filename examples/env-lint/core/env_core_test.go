package env_core

import (
	"reflect"
	"testing"
)

func TestEnvCoreEndToEnd(t *testing.T) {
	if got := ParseEnvKey("  API_KEY = secret "); got != "API_KEY" {
		t.Fatalf("expected API_KEY, got %q", got)
	}
	if got := ParseEnvKey("  # comment"); got != "" {
		t.Fatalf("expected empty for comment, got %q", got)
	}
	dups := FindDuplicateKeys([]string{"A=1", "B=2", "A=3", "# ignore"})
	if !reflect.DeepEqual(dups, []string{"A"}) {
		t.Fatalf("unexpected duplicates: %#v", dups)
	}
	missing := FindMissingKeys([]string{"A=1", "B=2"}, []string{"A", "B", "C", "D=default"})
	if !reflect.DeepEqual(missing, []string{"C", "D"}) {
		t.Fatalf("unexpected missing: %#v", missing)
	}
}
