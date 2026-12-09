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
