# md_core Design

## 共用型別
本單元無共用 struct/enum/trait；三個函式皆為 `&str -> String` 的自由函式。`型別.rs` 僅含說明註解。

## 微結構選擇
- `escape_html`：用 `match c { ... }` 對照表，不用 4 段 `if/else if`。
- `render_inline`：用單一 `hit: Option<(usize, String)>` 變數 + 最後一次 `match hit` 統一 flush `plain`，避免每個分支重複 flush 邏輯。
- `render_markdown`：用 `Vec<String> blocks` 累積每個 block，最後 `blocks.join("\n")`，不用手動維護分隔符。

### escape_html
- 拿到：`input: &str`（不可為 None；空字串合法；可含多位元組 UTF-8）
- 交出：`String`
- 要做的事：建立 `out = String::with_capacity(input.len())`；用 `for c in input.chars()` 逐字元走訪；`match c`：`'&'` -> `out.push_str("&amp;")`；`'<'` -> `out.push_str("&lt;")`；`'>'` -> `out.push_str("&gt;")`；`'"'` -> `out.push_str("&quot;")`；其他 `_` -> `out.push(c)`；迴圈結束回傳 `out`。單引號 `'` 不轉義。
- 例子：`escape_html("")` -> `""`；`escape_html("plain")` -> `"plain"`；`escape_html("a & b < c > d \" e")` -> `"a &amp; b &lt; c &gt; d &quot; e"`；`escape_html("'")` -> `"'"`；`escape_html("&amp;")` -> `"&amp;amp;"`（`&` 先被轉義）。

### render_inline
- 拿到：`text: &str`（不可為 None；空字串合法；可含多位元組 UTF-8）
- 交出：`String`（HTML 片段；不包外層 tag）
- 要做的事：建立 `(mut out, mut s) = (String::new(), text)`，用 `while !s.is_empty()` 依序檢查前綴（反引號 -> `[[` -> `[` -> `**` -> `*`）：(1) `` `a` `` -> `<code>{escape_html(a)}</code>`；(2) `[[inner]]` -> `split_once('|').unwrap_or((inner, inner))`，對 `t.trim()` 去除結尾大小寫無關 `.md` 一次後 `split_whitespace().join(" ").to_lowercase()` 得 `norm`，輸出 `<a class="wikilink" data-target="{escape_html(&norm)}">{escape_html(d.trim())}</a>`；(3) `[label](url)` -> `<a href="{escape_html(url)}">{render_inline(label)}</a>`；(4) `**a**` -> `<strong>{render_inline(a)}</strong>`；(5) `*a*`（僅當 `!s.starts_with("**")` 且 `!a.is_empty()`）-> `<em>{render_inline(a)}</em>`；(6) 皆不符時取第一個字元 `escape_html` 後推進 `s`；最後回傳 `out`。採用扁平 `strip_prefix().and_then(|r| r.split_once(...))` 寫法，不用額外 `plain` 暫存與 `hit` 變數。
- 例子：`render_inline("")` -> `""`；`render_inline("plain & <text>")` -> `"plain &amp; &lt;text&gt;"`；`render_inline("`a < b`")` -> `"<code>a &lt; b</code>"`；`render_inline("[[Project Alpha|Alpha]]")` -> `"<a class=\"wikilink\" data-target=\"project alpha\">Alpha</a>"`；`render_inline("[[Note.md]]")` -> `"<a class=\"wikilink\" data-target=\"note\">Note.md</a>"`；`render_inline("[Google](https://x.com?a=1&b=2)")` -> `"<a href=\"https://x.com?a=1&amp;b=2\">Google</a>"`；`render_inline("**bold** and *italic*")` -> `"<strong>bold</strong> and <em>italic</em>"`；`render_inline("**a *b* c**")` -> `"<strong>a <em>b</em> c</strong>"`；`render_inline("unclosed `code")` -> `"unclosed `code"`。
- compare：路數 7、巢狀 2、行數 35（勝出：B）

### render_markdown
- 拿到：`source: &str`（不可為 None；空字串合法；`source.lines()` 會自動處理 `\r\n`）
- 交出：`String`（多個 block 以 `\n` 連接；空輸入回傳空字串）
- 要做的事：用扁平 `blocks: Vec<(String, String, String)>`（存 `(open_tag, close_tag, body)`）與 `code = false` 單次走訪 `source.lines()`：(1) 若 `l.trim_start().strip_prefix("```")` 成立，反轉 `code`，開啟時推入 `(<pre><code[ class="language-..."]>, </code></pre>, "")` 並 `continue`；(2) 若 `code` 為真，將 `escape_html(&format!("{l}\n"))` 接到最後一個 block 的 `body` 並 `continue`；(3) 依序判別每行（用 `Option` 串接）：ATX 標題（嚴格 1–6 個 `#` 接空格，7 個以上視為段落）、無序清單（`- ` 或 `* ` -> `<li>{render_inline(item.trim())}</li>\n`）、有序清單（數字接 `. ` -> `<li>{render_inline(item.trim())}</li>\n`）、空行（`""`）、否則段落（`render_inline(l.trim())`）；(4) 連續同類型 `ul`/`ol`/`p` 合併到最後一個 block（`p` 以單一空格連接，清單項目已帶 `\n`），最後過濾空 block 並以 `format!("{o}{b}{c}")` 串接 `\n` 回傳。
- 例子：`render_markdown("")` -> `""`；`render_markdown("# Home\nSee [[Project Alpha|Alpha]] #index\n```\n[[Ignored]] #nope\n```")` -> `"<h1>Home</h1>\n<p>See <a class=\"wikilink\" data-target=\"project alpha\">Alpha</a> #index</p>\n<pre><code>[[Ignored]] #nope\n</code></pre>"`；`render_markdown("```rust\nlet x = 1 < 2;\n```")` -> `"<pre><code class=\"language-rust\">let x = 1 &lt; 2;\n</code></pre>"`；`render_markdown("- a\n- b")` -> `"<ul><li>a</li>\n<li>b</li>\n</ul>"`；`render_markdown("1. a\n2. b")` -> `"<ol><li>a</li>\n<li>b</li>\n</ol>"`；`render_markdown("####### seven")` -> `"<p>####### seven</p>"`；`render_markdown("line1\nline2")` -> `"<p>line1 line2</p>"`；`render_markdown("# H\n\npara")` -> `"<h1>H</h1>\n<p>para</p>"`。
- compare：路數 8、巢狀 3、行數 35（勝出：B）

## Dry-run（seam 範例端到端）
輸入 `source = "# Home\nSee [[Project Alpha|Alpha]] #index\n```\n[[Ignored]] #nope\n```"`：
1. `render_markdown` 第 1 行 `# Home` -> `hashes=1`、`trimmed[1..]` 以空格開頭 -> `<h1>Home</h1>`。
2. 第 2 行進入段落 -> `render_inline("See [[Project Alpha|Alpha]] #index")`：`[[` 分支取 `inner="Project Alpha|Alpha"`、`t="Project Alpha"`、`d="Alpha"`、`norm="project alpha"` -> `<a class="wikilink" data-target="project alpha">Alpha</a>`；其餘 plain `See ` 與 ` #index` 被 `escape_html` 原樣保留 -> `<p>See <a class="wikilink" data-target="project alpha">Alpha</a> #index</p>`。
3. 第 3 行 ` ``` ` 開啟 code block，`lang=""`，收集 `[[Ignored]] #nope\n`，`escape_html` 後 -> `<pre><code>[[Ignored]] #nope\n</code></pre>`。
4. `blocks.join("\n")` -> `"<h1>Home</h1>\n<p>See <a class=\"wikilink\" data-target=\"project alpha\">Alpha</a> #index</p>\n<pre><code>[[Ignored]] #nope\n</code></pre>"`，與 structure_map 的 seam 完全一致。

## Requirement Coverage
- 1: escape_html
- 2: render_inline
- 3: render_markdown
