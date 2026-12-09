use loccount::{count, language_for_path, Counts, Syntax, C_STYLE, HASH_STYLE, JS_STYLE, RUST_STYLE};

fn c(lines: usize, code: usize, comments: usize, blanks: usize) -> Counts {
    Counts { lines, code, comments, blanks }
}

fn assert_counts(src: &str, syn: &Syntax, want: Counts) {
    let got = count(src, syn);
    assert_eq!(got, want, "source:\n{src}");
    assert_eq!(got.lines, got.code + got.comments + got.blanks);
}

#[test]
fn empty_and_trailing_newline() {
    assert_counts("", &C_STYLE, c(0, 0, 0, 0));
    assert_counts("\n", &C_STYLE, c(1, 0, 0, 1));
    assert_counts("int x;", &C_STYLE, c(1, 1, 0, 0));
    assert_counts("int x;\n", &C_STYLE, c(1, 1, 0, 0));
    assert_counts("int x;\r\n\r\n// c\r\n", &C_STYLE, c(3, 1, 1, 1));
}

#[test]
fn blanks_with_whitespace() {
    assert_counts("a();\n   \n\t\nb();\n", &C_STYLE, c(4, 2, 0, 2));
}

#[test]
fn line_comments() {
    assert_counts("// one\n   // two\nx = 1;\n", &C_STYLE, c(3, 1, 2, 0));
}

#[test]
fn mixed_code_and_comment_is_code() {
    assert_counts("x = 1; // trailing\n/* lead */ y = 2;\nz /* mid */ = 3;\n", &C_STYLE, c(3, 3, 0, 0));
    assert_counts("x = 1  # trailing\n", &HASH_STYLE, c(1, 1, 0, 0));
}

#[test]
fn block_comments() {
    let src = "/*\n * doc\n\n */\nint main() {}\n/* one */\n";
    // the empty line inside the comment counts as blank
    assert_counts(src, &C_STYLE, c(6, 1, 4, 1));
    // code after a block close on the same line
    assert_counts("/* a\n b */ int x;\n", &C_STYLE, c(2, 1, 1, 0));
}

#[test]
fn nested_block_comments_only_when_enabled() {
    let src = "/* outer\n/* inner */\nstill comment in Rust */\nfn main() {}\n";
    assert_counts(src, &RUST_STYLE, c(4, 1, 3, 0));
    // In C the first */ closes the comment, so line 3 is code.
    assert_counts(src, &C_STYLE, c(4, 2, 2, 0));
}

#[test]
fn comment_markers_inside_strings() {
    let src = concat!(
        "let url = \"http://example.com\";\n",
        "let s = \"/* not a comment */\";\n",
        "\"// just a string\"\n",
    );
    assert_counts(src, &C_STYLE, c(3, 3, 0, 0));
    // after the string closes, a real comment does not turn the line into a comment
    assert_counts("s = \"a//b\"; // real\n", &C_STYLE, c(1, 1, 0, 0));
    // string ends before /* so the following lines are in a comment
    assert_counts("s = \"x\"; /* start\nstill\n*/\n", &C_STYLE, c(3, 1, 2, 0));
}

#[test]
fn escaped_quotes_in_strings() {
    // "He said \"/* hi */\"" : the \" does not close the string
    let src = "s = \"He said \\\"/* hi */\\\" ok\";\n// comment\n";
    assert_counts(src, &C_STYLE, c(2, 1, 1, 0));
    // escaped backslash before the closing quote: "\\" then a real comment line
    let src = "s = \"C:\\\\\";\n/* c */\n";
    assert_counts(src, &C_STYLE, c(2, 1, 1, 0));
    // Hash style: '#' inside strings is not a comment
    assert_counts("print(\"#1\", '#2', \"\\\"#3\")\n# real\n", &HASH_STYLE, c(2, 1, 1, 0));
}

#[test]
fn char_literals_and_lifetimes() {
    // '"' must not open a string
    assert_counts("char q = '\"';\n// comment\n", &C_STYLE, c(2, 1, 1, 0));
    assert_counts("let q = '\\'';\n// comment\n", &RUST_STYLE, c(2, 1, 1, 0));
    // Rust lifetimes are plain code, not string openers
    assert_counts("fn f<'a>(x: &'a str) {}\n// c\n", &RUST_STYLE, c(2, 1, 1, 0));
}

#[test]
fn rust_multiline_strings() {
    let src = "let s = \"line one\n// inside string\n\nend\";\n// real\n";
    assert_counts(src, &RUST_STYLE, c(5, 4, 1, 0));
}

#[test]
fn non_multiline_string_reset_at_eol() {
    // an unterminated C string must not swallow the next line's comment
    assert_counts("s = \"oops\n// comment\n", &C_STYLE, c(2, 1, 1, 0));
}

#[test]
fn js_quotes() {
    assert_counts("const a = '//x'; const b = `/*`;\n// c\n", &JS_STYLE, c(2, 1, 1, 0));
}

#[test]
fn hash_style() {
    let src = "#!/bin/sh\n# comment\n\necho hi\n";
    assert_counts(src, &HASH_STYLE, c(4, 1, 2, 1));
}

#[test]
fn unicode_is_safe() {
    assert_counts("// héllo wörld\nlet s = \"日本/*語\"; /* ü */\n", &RUST_STYLE, c(2, 1, 1, 0));
}

#[test]
fn language_detection() {
    assert_eq!(language_for_path("src/main.rs").unwrap().name, "Rust");
    assert_eq!(language_for_path("a/b/c.PY").unwrap().name, "Python");
    assert_eq!(language_for_path("Makefile").unwrap().name, "Makefile");
    assert_eq!(language_for_path("x/Dockerfile").unwrap().name, "Dockerfile");
    assert_eq!(language_for_path("lib.ts").unwrap().name, "TypeScript");
    assert!(language_for_path("README").is_none());
    assert!(language_for_path(".gitignore").is_none());
    assert!(language_for_path("notes.txt").is_none());
    assert!(language_for_path("src/main.rs").unwrap().syntax.nested);
    assert!(!language_for_path("main.c").unwrap().syntax.nested);
}

#[test]
fn counts_add() {
    let mut a = c(1, 1, 0, 0);
    a.add(&c(3, 1, 1, 1));
    assert_eq!(a, c(4, 2, 1, 1));
}
