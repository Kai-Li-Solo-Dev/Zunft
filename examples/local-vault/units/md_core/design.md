### escape_html
- 拿到：input: &str
- 交出：String
- 要做的事：replace & with &amp;; replace < with &lt;; replace > with &gt;; replace " with &quot;; return result
- 例子：
  - escape_html("a < b & c") => "a &lt; b &amp; c"
  - escape_html("") => ""
  - escape_html("\"test\"") => "&quot;test&quot;"

### render_inline
- 拿到：text: &str
- 交出：String
- 要做的事：
  - scan text left-to-right;
  - handle inline code spans: `code` -> <code>escaped</code>;
  - handle wiki-links: [[target|display]] -> <a class="wikilink" data-target="normalized_target">escaped_display</a>;
  - handle standard links: [label](url) -> <a href="escaped_url">rendered_label</a>;
  - handle bold: **text** -> <strong>rendered</strong>;
  - handle italic: *text* -> <em>rendered</em>;
  - escape plain text via escape_html;
  - return combined result
- 例子：
  - render_inline("See [[Project Alpha]]") => "See <a class=\"wikilink\" data-target=\"project alpha\">Project Alpha</a>"
  - render_inline("`code` *italic*") => "<code>code</code> <em>italic</em>"
  - render_inline("**bold** [link](url)") => "<strong>bold</strong> <a href=\"url\">link</a>"
- compare：路數 7、巢狀 2、行數 35（勝出：B）

### render_markdown
- 拿到：source: &str
- 交出：String
- 要做的事：
  - split source into lines;
  - maintain block state machine;
  - handle fenced code blocks: ```lang\ncontent\n``` -> <pre><code class="language-lang">escaped_content</code></pre>;
  - handle ATX headings: # heading -> <h1>rendered</h1>;
  - handle unordered lists: - item -> <ul><li>rendered</li></ul>;
  - handle ordered lists: 1. item -> <ol><li>rendered</li></ol>;
  - handle paragraphs: consecutive plain lines -> <p>rendered</p>;
  - join blocks with \n;
  - return result
- 例子：
  - render_markdown("# Heading\n```\ncode\n```") => "<h1>Heading</h1>\n<pre><code>code\n</code></pre>"
  - render_markdown("- item\n* item") => "<ul><li>item</li>\n<li>item</li></ul>"
  - render_markdown("1. item\n2. item") => "<ol><li>item</li>\n<li>item</li></ol>"
- compare：路數 8、巢狀 3、行數 34（勝出：B）

## Requirement Coverage
- 1: escape_html
- 2: render_inline
- 3: render_markdown
