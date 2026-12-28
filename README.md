# code-focus

Read targeted source excerpts across files and skip unchanged full reads.

在多个大文件里查同一段逻辑时，`code-focus` 只显示匹配处、相邻代码和原始行号。相邻命中会合并，达到输出上限后会提示省略位置。适用于跨文件追踪调用链，或同一轮中反复核对源码。

## 安装

需要 Python 3.10+，只使用标准库。以下命令适用于 macOS、Linux 和 WSL。

```sh
skills="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills"
git clone https://github.com/zzzzzj222/code-focus.git "$skills/code-focus"
```

在新的 Codex 会话中用 `$code-focus` 点名调用。也可以在终端直接运行脚本。已有 Git 克隆时，用 `git -C "$skills/code-focus" pull --ff-only` 更新。

## 在 Codex 里使用

> $code-focus 从组件销毁入口追踪到定时器清理。查组件和调度器两个文件，给出相关行号及尚未清理的资源。

单文件只查一个符号时，直接用 `rg -n -C 2` 通常更简单。技能的调用方法见 [SKILL.md](SKILL.md)。

## 终端示例

安装后，在同一个终端用脚本自身做一次演示。

```sh
focus="$skills/code-focus/scripts/focus.py"
python3 "$focus" "$focus" -L 1:2
```

输出中的第一行包含路径和统计。按行号取片段时，关键词命中数可以为零。

```text
'…/focus.py' 命中 0 行，选取 2 行
1 #!/usr/bin/env python3
2 """Read selected, numbered source lines, or verify a still-visible full read."""
```

在项目根目录换成实际路径，多个关键词按“任一命中”处理。

```sh
python3 "$focus" src/player.ts src/scheduler.ts -q dispose -q clearTimeout -C 3 --limit 2400
python3 "$focus" src/player.ts -L 35:49 -L 88
```

| 参数 | 行为 |
| --- | --- |
| `-q TEXT` | 逐行查找区分大小写的字面量，可重复。 |
| `-C N` | 每个关键词命中行前后各取 N 行，默认 2。 |
| `-L N` 或 `-L A:B` | 从 1 开始，包含两个端点。可重复，也可与 `-q` 合用。 |
| `--limit N` | 片段正文共用的字符预算，默认 4800。计入行号和换行，标题与省略提示另计。 |
| `--full` | 读取完整源码并返回文件标记，单独使用，忽略片段预算。 |
| `--seen MARK` | 配合 `--full` 使用，可重复。路径和内容均未变时只返回标记及“未变”。 |

## 同一轮复读

```sh
python3 "$focus" src/player.ts --full
python3 "$focus" src/player.ts --full --seen 01234abcde56789abcde
```

第二条命令中的 20 位标记是示例，请替换为第一次输出的标记。只有上一份全文仍然完整可见时才复用它。标记由本机绝对路径和文件内容计算，脚本不写缓存。发生截断、上下文压缩或切换会话后，应重新读取所需片段。

## 读取边界

- 仅传入有权查看的普通 UTF-8 文件。每个文件上限 4 MiB。脚本会拒绝符号链接、含空字节的文件和部分常见敏感路径。
- 返回的源码可能包含敏感信息。路径排除规则无法识别写在普通源码里的密钥，请先检查读取范围。
- 多个文件按参数顺序共享预算。看到省略提示时，可单独用 `-L` 继续查看。没有匹配也会正常退出。
- 退出码 `0` 表示完成，`1` 表示至少一个文件读取失败，`2` 表示参数错误。


## 测试与许可

在仓库根目录运行 `python3 -m unittest discover -s tests -v`。测试使用临时源码文件。

[SKILL.md](SKILL.md) · [MIT 许可证](LICENSE)
