### is_valid_ident
- 拿到：name: &str
- 交出：bool
- 要做的事：检查name是否非空；检查第一个字符是否为ASCII字母或下划线；检查剩余字符是否为ASCII字母数字、下划线或连字符；返回true如果所有检查通过，否则false
- 例子：
  - "valid_name" -> true
  - "invalid-name" -> true
  - "1invalid" -> false
  - "" -> false
  - "_valid" -> true

### expand_vars
- 拿到：template: &str, vars: &[(String, String)]
- 交出：Result<String, String>
- 要做的事：遍历template查找所有{{key}}；trim key两边的空格；如果{{未闭合或key为空返回Err("invalid template".to_string())；如果key不在vars中返回Err("invalid template".to_string())；用vars中对应的值替换{{key}}；返回Ok(替换后的字符串)
- 例子：
  - ("hello {{name}}", &[("name".to_string(), "world".to_string())]) -> Ok("hello world")
  - ("hello {{ name }}", &[("name".to_string(), "world".to_string())]) -> Ok("hello world")
  - ("hello {{", &[]) -> Err("invalid template".to_string())
  - ("hello {{}}", &[]) -> Err("invalid template".to_string())
  - ("hello {{unknown}}", &[("name".to_string(), "world".to_string())]) -> Err("invalid template".to_string())

### parse_justfile
- 拿到：source: &str
- 交出：Result<Justfile, String>
- 要做的事：逐行处理 `source`，跳过空行和 `#` 注释；缩进行（前导空格或 tab）归属当前 recipe，trim 后调用 `expand_vars` 扩展并追加命令；变量绑定行（`key := "value"`）检查 `is_valid_ident`、双引号包裹与不重复，存入 `vars`；recipe 头行（`name: dep1 dep2`）检查 `is_valid_ident` 与不重复，新增 `Recipe { name, deps, commands }`；任何无效行／重复／无当前 recipe／扩展失败均返回 `Err("invalid justfile".to_string())`；返回 `Ok(Justfile { vars, recipes })`
- 例子：
  - ```
    ver := "1.0"
    lint:
      echo lint
    build: lint
      echo build-{{ver}}
    ``` -> Ok(Justfile { vars: [("ver".to_string(), "1.0".to_string())], recipes: [Recipe { name: "lint".to_string(), dependencies: vec![], commands: vec!["echo lint".to_string()] }, Recipe { name: "build".to_string(), dependencies: vec!["lint".to_string()], commands: vec!["echo build-1.0".to_string()] }] })
  - ```
    invalid := 1.0
    ``` -> Err("invalid justfile".to_string())
  - ```
    lint:
      echo lint
    lint:
      echo lint
    ``` -> Err("invalid justfile".to_string())
  - ```
    lint:
      echo {{unknown}}
    ``` -> Err("invalid justfile".to_string())
- compare：路數 8、巢狀 3、行數 31（勝出：B）

## Requirement Coverage
- 1: is_valid_ident
- 2: expand_vars
- 3: parse_justfile
