import re


def build_direct_messages(prompt_text, shared_text, language, fn_name, upstream_sigs):
    system_prompt = f"你是 {language} 程式碼產生器，只輸出單一函式 `{fn_name}`。\n規則：\n1. 只輸出 `{fn_name}` 這一個函式的程式碼，不要輸出其他函式、範例或說明。\n2. 禁止 docstring。\n3. 禁止任何註解。\n4. 禁止自行添加 must_do 未要求的額外過濾或條件。\n5. 禁止重新定義共用的 import 或型別。"

    parts = []

    if (shared_text or "").strip():
        parts.append("## Shared\n" + shared_text)

    if upstream_sigs:
        parts.append("## Upstream\n" + "\n".join("- " + s for s in upstream_sigs))

    parts.append("## Task\n" + (prompt_text or ""))

    user_prompt = "\n\n".join(parts)

    return (system_prompt, user_prompt)


def strip_code_fence(text):
    s = (text or "").strip()
    start = s.find("```")
    if start == -1:
        return s
    rest = s[start + 3:]
    nl = rest.find("\n")
    if nl == -1:
        return s
    body = rest[nl + 1:]
    end = body.find("```")
    if end == -1:
        return s
    return body[:end].strip()


def select_upstream_sigs(all_fn_sigs, target_name, target_body):
    body = target_body or ""
    out = []
    seen = set()
    for name, sig in all_fn_sigs or ():
        if not name:
            continue
        if name == target_name:
            continue
        if sig in seen:
            continue
        if not re.search(r"\b" + re.escape(name) + r"\b", body):
            continue
        seen.add(sig)
        out.append(sig)
    return out
