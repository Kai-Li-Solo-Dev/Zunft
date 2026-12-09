"""Hand-written line-count fixtures. style: "c" (// and /* */, no nesting), "c_nested" (Rust-style nesting), "hash" (#).
Expected values follow tokei's conventions: a line containing any code is `code`; a whitespace-only line is `blank`;
otherwise a line that is (part of) a comment is `comment`. `lines` = number of lines (a trailing newline does not add a line).
Cases marked policy depend on conventions the request does not pin down."""
import json
def c(name, style, src, blanks, comments, code, policy=False):
    lines = blanks + comments + code
    return {"name": name, "style": style, "source": src, "expect": {"lines": lines, "blanks": blanks, "comments": comments, "code": code}, "policy": policy}
CASES = [
    c("plain code", "c", "int a = 1;\nint b = 2;\n", 0, 0, 2),
    c("blank lines", "c", "a();\n\n   \n\tb();\n", 2, 0, 2),
    c("line comments", "c", "// one\n  // two\nx();\n", 0, 2, 1),
    c("trailing line comment is code", "c", "x(); // note\n", 0, 0, 1),
    c("block comment multi-line", "c", "/* a\n   b\n*/\nx();\n", 0, 3, 1),
    c("block then code same line is code", "c", "/* a */ x();\n", 0, 0, 1),
    c("code then block start", "c", "x(); /* start\n still\n end */\n", 0, 2, 1),
    c("block close then code", "c", "/* a\nb */ y();\n", 0, 1, 1),
    c("empty block comment", "c", "/**/\n", 0, 1, 0),
    c("two blocks on one line", "c", "/* a */ /* b */\n", 0, 1, 0),
    c("code between blocks", "c", "/* a */ x /* b */\n", 0, 0, 1),
    c("slashes inside string", "c", "s = \"// not a comment\";\n", 0, 0, 1),
    c("block opener inside string", "c", "s = \"/* not\";\nt = 1;\n", 0, 0, 2),
    c("escaped quote then comment", "c", "s = \"a\\\"//b\"; // real\n", 0, 0, 1),
    c("escaped quote keeps string open", "c", "s = \"x\\\" /* y\";\nz();\n", 0, 0, 2),
    c("comment opener after string", "c", "s = \"a\"; /* c\nd */\n", 0, 1, 1),
    c("string inside block comment ignored", "c", "/* \"not a string\nstill comment */\nx();\n", 0, 2, 1),
    c("no nesting in C", "c", "/* a /* b */ x();\n", 0, 0, 1),
    c("no nesting in C 2", "c", "/* a /* b */\ny();\n", 0, 1, 1),
    c("nesting enabled", "c_nested", "/* a /* b */ still */\nx();\n", 0, 1, 1),
    c("nesting multi-line", "c_nested", "/* a\n/* b\n*/\nstill\n*/\nx();\n", 0, 5, 1),
    c("nested then code", "c_nested", "/* /* */ */ x();\n", 0, 0, 1),
    c("hash comments", "hash", "# one\nx = 1\n  # two\n", 0, 2, 1),
    c("hash trailing comment is code", "hash", "x = 1  # note\n", 0, 0, 1),
    c("hash inside string", "hash", "s = \"# not\"\n", 0, 0, 1),
    c("hash escaped quote", "hash", "s = \"a\\\"#b\" # c\nt = 2\n", 0, 0, 2),
    c("slashes are code in hash style", "hash", "// not a comment here\n", 0, 0, 1),
    c("empty file", "c", "", 0, 0, 0),
    c("no trailing newline", "c", "x();\n// c", 0, 1, 1),
    c("only blanks", "hash", "\n\n\n", 3, 0, 0),
    c("policy: blank line inside block comment counts as blank", "c", "/* a\n\nb */\n", 1, 2, 0, policy=True),
    c("policy: CRLF line endings", "c", "x();\r\n// c\r\n\r\n", 1, 1, 1, policy=True),
]
json.dump(CASES, open("count_cases.json", "w"), indent=1)
print(len(CASES), "count cases,", sum(x["policy"] for x in CASES), "policy")
