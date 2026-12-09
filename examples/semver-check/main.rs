#[path = "core/semver_core.rs"]
mod semver_core;

use semver_core::pick_latest_matching;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 2 {
        eprintln!("Usage: semver-check <caret_min> <version1> [version2 ...]");
        std::process::exit(2);
    }
    let min = &args[0];
    let refs: Vec<&str> = args[1..].iter().map(String::as_str).collect();
    match pick_latest_matching(&refs, min) {
        Ok(Some(v)) => println!("{}.{}.{}", v.major, v.minor, v.patch),
        Ok(None) => println!("no matching version"),
        Err(e) => {
            eprintln!("error: {e}");
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use semver_core::{parse_semver, satisfies_caret, SemVer};

    #[test]
    fn test_parse_semver_valid_and_invalid() {
        assert_eq!(
            parse_semver(" 1.2.3 "),
            Ok(SemVer { major: 1, minor: 2, patch: 3 })
        );
        assert!(parse_semver("01.2.3").is_err());
        assert!(parse_semver("1.2").is_err());
        assert!(parse_semver("1.2.x").is_err());
    }

    #[test]
    fn test_satisfies_caret_rules() {
        let min_1 = SemVer { major: 1, minor: 2, patch: 3 };
        assert!(satisfies_caret(&SemVer { major: 1, minor: 9, patch: 0 }, &min_1));
        assert!(!satisfies_caret(&SemVer { major: 2, minor: 0, patch: 0 }, &min_1));

        let min_0 = SemVer { major: 0, minor: 2, patch: 3 };
        assert!(satisfies_caret(&SemVer { major: 0, minor: 2, patch: 9 }, &min_0));
        assert!(!satisfies_caret(&SemVer { major: 0, minor: 3, patch: 0 }, &min_0));

        let min_00 = SemVer { major: 0, minor: 0, patch: 3 };
        assert!(satisfies_caret(&SemVer { major: 0, minor: 0, patch: 3 }, &min_00));
        assert!(!satisfies_caret(&SemVer { major: 0, minor: 0, patch: 4 }, &min_00));
    }

    #[test]
    fn test_pick_latest_matching() {
        let candidates = ["1.0.0", "1.4.2", "1.9.1", "2.0.0"];
        assert_eq!(
            pick_latest_matching(&candidates, "1.2.0"),
            Ok(Some(SemVer { major: 1, minor: 9, patch: 1 }))
        );
        assert_eq!(pick_latest_matching(&candidates, "2.1.0"), Ok(None));
        assert!(pick_latest_matching(&candidates, "bad").is_err());
    }
}
