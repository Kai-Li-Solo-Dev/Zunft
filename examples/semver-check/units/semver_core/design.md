### satisfies_caret
- 拿到：ver: &SemVer, min: &SemVer
- 交出：bool
- 要做的事：return false if ver < min; if min.major > 0, return ver.major == min.major; else if min.minor > 0, return ver.major == 0 && ver.minor == min.minor; else return ver == min
- 例子：
  - (SemVer { major: 1, minor: 2, patch: 3 }, SemVer { major: 1, minor: 2, patch: 3 }) -> true
  - (SemVer { major: 1, minor: 2, patch: 3 }, SemVer { major: 1, minor: 2, patch: 4 }) -> false
  - (SemVer { major: 1, minor: 2, patch: 3 }, SemVer { major: 2, minor: 0, patch: 0 }) -> false
  - (SemVer { major: 0, minor: 2, patch: 3 }, SemVer { major: 0, minor: 2, patch: 4 }) -> false
  - (SemVer { major: 0, minor: 2, patch: 3 }, SemVer { major: 0, minor: 2, patch: 3 }) -> true

### parse_semver
- 拿到：input: &str
- 交出：Result<SemVer, String>
- 要做的事：trim whitespace; split by '.' and require exactly 3 parts; validate each part: non-empty ASCII digits, no leading zero when length > 1, parse as u64; return Ok(SemVer { major, minor, patch }) or Err("invalid semver".to_string())
- 例子：
  - "1.2.3" -> Ok(SemVer { major: 1, minor: 2, patch: 3 })
  - "01.2.3" -> Err("invalid semver".to_string())
  - "1.2" -> Err("invalid semver".to_string())
  - "1.2.3.4" -> Err("invalid semver".to_string())
  - "1.2.x" -> Err("invalid semver".to_string())
  - " 1.2.3 " -> Ok(SemVer { major: 1, minor: 2, patch: 3 })

### pick_latest_matching
- 拿到：versions: &[&str], caret_min: &str
- 交出：Result<Option<SemVer>, String>
- 要做的事：parse min = parse_semver(caret_min)?; iterate versions, parse each with parse_semver(raw)?, keep those where satisfies_caret(&v, &min) is true, track maximum SemVer; return Ok(best) or Ok(None) if no version matches
- 例子：
  - (["1.0.0", "1.4.2", "2.0.0"], "1.2.0") -> Ok(Some(SemVer { major: 1, minor: 4, patch: 2 }))
  - (["1.0.0", "1.4.2", "2.0.0"], "2.2.0") -> Ok(None)
  - (["1.0.0", "1.4.2", "2.0.0"], "invalid") -> Err("invalid semver".to_string())
