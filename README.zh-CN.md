[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/SliceDenomLens/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="SliceDenomLens · 四个切片成员，三个独立样本" width="100%">

**核对分组指标的分母与共享样本 ID，判断微平均是否把同一样本计算了多次。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

白天和雨天切片各有两条记录，却共同包含样本 `b`。四次计入只对应三个不同样本。报告的微平均 0.75 与计数相符，仍需复核。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python slicedenomlens.py examples/overlap.json --json
```

[输入](examples/overlap.json) → [完整报告](examples/overlap.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="day 和 rain 都包含 b。微平均以四次归属计算得 0.75，但实际只有三个不同的样本 ID。" width="100%">

> 报告中写清分母的含义。若要统计去重后的得分，需要每个样本的结果或明确的交叠处理规则。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{
  "slices": 2,
  "samples": 4,
  "micro": 0.75,
  "macro": 0.75,
  "weighted": 0.75,
  "unique_samples": 3,
  "repeated_memberships": 1
}
```

</details>

## 怎样核对分母

在各切片中加入 `sample_ids` 以核对互斥性。每个数组需有恰好 `total` 个不同的非空白字符串，ID 按原值比较。任意一组声明 ID 后，其余组也必须声明。组内重复视为输入错误。跨组重叠则触发复核，`details.overlap` 列出相应样本与切片名称。

`samples` 统计计入次数。`repeated_memberships` 等于该数量减去 `unique_samples`。三个平均值仍按原始记录计算。仅靠汇总计数无法推断重复样本是否正确，因此不生成去重后的准确率。若只核对计数，在所有组中省略 ID 即可。

## 为什么用 SliceDenomLens

- 宏平均被标成微平均。
- 分组缺失。
- 大组的样本量掩盖小组表现。

## 工作原理

核对所有预期切片是否齐全。分别按正确数和总数汇总、按切片等权平均、按指定权重平均，得到微平均、宏平均和加权准确率，再与已报告结果比较。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python slicedenomlens.py examples/clean.json
python -m pip install .
slicedenomlens examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
slicedenomlens examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="SliceDenomLens 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from slicedenomlens import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["reported"]["micro"] = 0.7
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "slices": 2,
  "samples": 12,
  "micro": 0.8333333333333334,
  "macro": 0.7,
  "weighted": 0.8333333333333334
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
slicedenomlens examples/clean.json --json > report.json
```

## 输入与输出

`slices` 的每项包含唯一 `id`、整数正确数 `correct` 和正整数样本总数 `total`。权重 `weight` 必须为正，省略时使用该切片的 `total`。`expected_slices` 列出全部预期 ID。`reported` 可提供 [0, 1] 内的 `micro`、`macro`、`weighted`，默认容差 `tolerance` 为 `1e-6`。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `expected_slices` | 数组 (2) | 数组 (3) |
| `slices` | 数组 (2) | 数组 (2) |
| `reported` | 对象 (2) | 对象 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `slices` | `2` | `2` |
| `samples` | `12` | `12` |
| `micro` | `0.8333333333333334` | `0.8333333333333334` |
| `macro` | `0.7` | `0.7` |
| `weighted` | `0.8333333333333334` | `0.8333333333333334` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
slicedenomlens [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

仅当切片互斥时，微平均才等于合并样本的准确率。是否应采用给定权重，还需结合评估目的判断。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
