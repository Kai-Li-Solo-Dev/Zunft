import re


def _dict_keys(d):
    return [k for k in d if isinstance(k, str) and k]


def collect_expected_dict_keys(cases):
    keys = []
    for case in cases:
        want = case.get("預期")
        if isinstance(want, dict) and "丟出" not in want:
            keys.extend(_collect_keys_from_dict(want))
        elif isinstance(want, list) and want:
            keys.extend(k for e in want if isinstance(e, dict) for k in _dict_keys(e))
    return list(dict.fromkeys(keys))


def check_exception_format(fn_name, cases):
    errors = []
    pattern = r"^[A-Za-z_][A-Za-z0-9_]*(Error|Exception)\s*:"
    for idx, case in enumerate(cases, 1):
        want = case.get("預期")
        if isinstance(want, str) and re.match(pattern, want.strip()):
            errors.append(
                f"cases_{fn_name}.json 第 {idx} 題把例外寫成字串，請改用 丟出/訊息 物件"
            )
        elif isinstance(want, dict) and "丟出" in want:
            thrown = want["丟出"]
            if not isinstance(thrown, str) or not thrown:
                errors.append(
                    f"cases_{fn_name}.json 第 {idx} 題的「丟出」例外格式不合法"
                )
            elif "訊息" in want and not isinstance(want["訊息"], str):
                errors.append(
                    f"cases_{fn_name}.json 第 {idx} 題的「丟出」例外格式不合法"
                )
    return errors


def check_spec_key_coverage(fn_name, fn_spec_text, cases):
    keys = collect_expected_dict_keys(cases)
    missing = [k for k in keys if k not in fn_spec_text]
    if missing:
        return [f"cases_{fn_name}.json 預期包含鍵 {missing}，但 設計.md 的 {fn_name} 段落未明寫（請補進規格避免 Code Builder 盲猜）"]
    return []


def _collect_keys_from_dict(d):
    keys = _dict_keys(d)

    for v in d.values():
        if not isinstance(v, list):
            continue
        keys.extend([k for e in v if isinstance(e, dict) for k in _dict_keys(e)])

    return keys
