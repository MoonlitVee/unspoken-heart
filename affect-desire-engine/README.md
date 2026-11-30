# Affect Desire Engine

一个可独立接入聊天机器人的“情绪 + 欲望”双状态机。模型只在状态明显变化时，于回复末尾附加一个很短的 `⟦AD:...⟧` 事件；服务器负责解析、结算、自然退潮和保存，不需要额外调用模型。

本仓库只包含通用引擎和虚构示例，不包含任何真实聊天记录、人格提示词、账号、密钥或应用数据库。

## 它解决什么

- 20 种可持续但会自然退潮的情绪；
- 独立的欲望、克制、欲望焦点与余韵；
- 离线时间衰减和真实对话按轮回落；
- 新鲜期、退潮期、静默期三档表达权重；
- 流式回复末尾事件解析，不把内部标签展示给用户；
- 无额外模型请求；
- 可选 SQLite 存储；
- 动态背景可以放在缓存断点之后，不污染稳定前缀。

## 状态流

```text
稳定协议 + 历史消息 + 当前用户消息
                     ↓
                  模型回复
                     ↓
         正文 + 可选的 ⟦AD:...⟧
              ↓              ↓
         正文交给用户      解析事件
                              ↓
               服务端 transition() 结算
                              ↓
                 SQLite / 自有存储保存
                              ↓
        下一轮在当前消息后附 background()
```

## 快速开始

需要 Python 3.10 或更高版本。

```bash
python -m venv .venv
# Windows
.venv\Scripts\python -m pip install -e ".[test]"
.venv\Scripts\python -m pytest
.venv\Scripts\python examples\demo.py
```

Linux / macOS：

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[test]"
.venv/bin/python -m pytest
.venv/bin/python examples/demo.py
```

## 最小接入

```python
from affect_desire_engine import AffectStore, InlineAffect, background, protocol

# 1. protocol() 的结果作为稳定协议提供给模型。
stable_instruction = protocol()

# 2. 流式输出经过解析器。
parser = InlineAffect()
visible_text = parser.feed(
    "我确实有点想你。⟦AD:e=yearning;f=closeness;w=想继续聊⟧",
    final=True,
)
assert visible_text == "我确实有点想你。"

# 3. 保存事件并生成下一轮动态背景。
with AffectStore("affect.sqlite3") as store:
    snapshot = store.apply("conversation-id", parser.event)
    one_shot_background = background(snapshot)
```

如果你的应用已经有数据库，只用 `initial()`、`transition()`、`tick()`、`wrap()` 和 `background()` 即可，不必使用 `AffectStore`。

## 成人或直白表达

直白的欲望表达不是默认行为。需要时显式开启：

```python
stable_instruction = protocol(explicit_desire_language=True)
```

这个开关只改变稳定协议，不改变状态机。生产环境中选定后应保持不变，避免无意义地改变缓存前缀。

## 缓存接入原则

建议按以下顺序组装模型输入：

1. 稳定系统提示和 `protocol()`；
2. 可缓存的历史消息；
3. 当前用户消息；
4. `background(snapshot)` 返回的一次性动态背景。

不要把 `background()` 放进长期稳定前缀，也不要写入可重放历史。结构正确只代表具备复用条件，实际缓存命中仍应以模型供应商返回的用量字段为准。

## 事件格式

```text
⟦AD:e=warm;f=closeness;w=想继续聊;o=还有话没说完;a=1⟧
```

- `e`：20 种情绪或一次性指令 `resolved`；
- `f`：`none / closeness / intimacy / conversation / action`；
- `w`：32 字内具体念头，`-` 清空；
- `o`：48 字内未完事项，`-` 清空；
- `a`：`1` 开启 2.5 小时余韵，`0` 结束。

没有明显变化时不输出事件。每轮最多一个，总长度不超过 120 字符。

## 设计文档

- [架构与接入边界](docs/ARCHITECTURE.md)
- [状态与参数说明](docs/SPEC.md)

## 许可证

MIT。你可以使用、修改和分发，但请保留许可证声明。

