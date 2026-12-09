[PASS] kp-audit ignore_core (26.8s)

### 逐條需求覆核

1. **REQ-1: PASS** - `design.md` 中的 `ParseIgnoreRule` 部分詳細描述了如何處理空白、註解、前導 `!`、尾隨 `/` 以及前導 `/` 的情況，並且在 `cases_ParseIgnoreRule.json` 中有對應的測試案例，涵蓋了所有情況。
2. **REQ-2: PASS** - `design.md` 中的 `MatchRule` 部分詳細描述了如何處理 `DirOnly`、`Anchored` 以及路徑匹配的情況，並且在 `cases_MatchRule.json` 中有對應的測試案例，涵蓋了所有情況。
3. **REQ-3: PASS** - `design.md` 中的 `IsIgnored` 部分詳細描述了如何處理父目錄前綴檢查以及規則匹配的情況，並且在 `cases_IsIgnored.json` 中有對應的測試案例，涵蓋了所有情況。

### 其他維度比對

1. **欄位／命名／規格漂移** - 無發現不一致之處。`IgnoreRule` 結構體中的欄位（`Pattern`, `Negated`, `DirOnly`, `Anchored`）在 `design.md` 和 `cases` 中保持一致。
2. **冗餘或過度設計** - 無發現冗餘或過度設計。每個函式的設計都符合需求，並且沒有多餘的邏輯。
3. **商業邏輯／互斥漏洞** - 無發現邏輯漏洞。`IsIgnored` 函式中的父目錄前綴檢查和規則匹配邏輯與 Git 的 `.gitignore` 規則一致，並且在 `cases` 中有相應的測試案例。
4. **現場關鍵反例缺口** - 無發現關鍵反例缺口。`cases` 中的測試案例涵蓋了所有關鍵情況，包括空行、註解行、否定規則、目錄規則、錨定規則等。

### 最終結論

VERDICT: PASS
