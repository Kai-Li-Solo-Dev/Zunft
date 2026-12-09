#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct SemVer {
    pub major: u64,
    pub minor: u64,
    pub patch: u64,
}

pub fn satisfies_caret(ver: &SemVer, min: &SemVer) -> bool {
    if ver < min {
        return false;
    }
    if min.major > 0 {
        return ver.major == min.major;
    } else if min.minor > 0 {
        return ver.major == 0 && ver.minor == min.minor;
    } else {
        return ver == min;
    }
}

pub fn parse_semver(input: &str) -> Result<SemVer, String> {
    let trimmed = input.trim();
    let parts: Vec<&str> = trimmed.split('.').collect();
    if parts.len() != 3 {
        return Err("invalid semver".to_string());
    }
    let mut nums = [0u64; 3];
    for (i, part) in parts.iter().enumerate() {
        if part.is_empty() || !part.bytes().all(|b| b.is_ascii_digit()) {
            return Err("invalid semver".to_string());
        }
        if part.len() > 1 && part.starts_with('0') {
            return Err("invalid semver".to_string());
        }
        match part.parse::<u64>() {
            Ok(n) => nums[i] = n,
            Err(_) => return Err("invalid semver".to_string()),
        }
    }
    Ok(SemVer {
        major: nums[0],
        minor: nums[1],
        patch: nums[2],
    })
}

pub fn pick_latest_matching(versions: &[&str], caret_min: &str) -> Result<Option<SemVer>, String> {
    let min = parse_semver(caret_min)?;
    let mut best: Option<SemVer> = None;
    for raw in versions {
        let v = parse_semver(raw)?;
        if satisfies_caret(&v, &min) {
            if best.as_ref().map_or(true, |b| &v > b) {
                best = Some(v);
            }
        }
    }
    Ok(best)
}
