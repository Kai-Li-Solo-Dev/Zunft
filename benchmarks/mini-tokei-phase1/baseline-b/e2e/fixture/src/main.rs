// Entry point
/* outer /* nested */ still a comment */

fn main() {
    let url = "http://example.com"; // trailing comment
    let s = "He said \"/* not a comment */\"";
    println!("{} {}", url, s);
}
