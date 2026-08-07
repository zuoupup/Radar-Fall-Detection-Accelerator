# 雷达连续跌倒检测加速器

本仓库是修改稿所述完整系统的开源实现。当前唯一 FPGA 金标准为 Vivado
2025.1 build 6140274、ZC702、`xc7z020clg484-1`、100 MHz 的全新重建结果，
数据通路同时包含 CDD、Light-STNet 和片上滑动 5 取 3 输出投票器。

历史 Vivado 2018.3/Virtex-7 工程保存在
[`archive/RADAR_FPGA_Vivado2018/`](archive/RADAR_FPGA_Vivado2018/) 中，仅用于
说明初稿数据来源，不参与修改稿的任何 FPGA 数值。

## 当前金标准

| 项目 | 完整含投票实现 |
|---|---:|
| 资源 | 6,460 LUT；6,101 FF；7.5 BRAM；7 DSP；1 PLL |
| 100-MHz routed timing | WNS +0.034 ns；WHS +0.048 ns；WPWS +3.000 ns；失败端点为 0 |
| 全路径延时 | 2.770680 ms/16-RDM decision，含 10-ns 投票更新周期 |
| 全路径功耗 | 0.265 W total = 0.159 W dynamic + 0.105 W device static |
| 全路径总能耗 | 45.89 uJ/RDM |
| 负载加权平均 | `p=3439/8055` 时为 23.14 uJ/RDM |
| 部署模型准确率 | A8/W4 per-channel 为 99.78% test-list-stream voted accuracy |

功耗来自 post-route 的默认 vectorless Vivado 估算，未使用 VCD/SAIF，置信度为
**Low**；它不是板级实测值。当前发布边界是 accelerator core，未虚构 ZC702
板级 LOC、IOSTANDARD 和外部 I/O delay，因而报告保留 NSTD-1、UCIO-1 和
TIMING-18，也不宣称可下载 bitstream。

## 投票逻辑

每次有效的有符号 8-bit NN score 产生一个 raw decision，`score > 0` 表示 fall。
只有 `nn_score_valid` 才推进历史；前四个有效输出直接透传，第五个开始对最近五个
有效输出执行至少三票的多数表决。CDD 拒绝或其他 valid 空洞不更新窗口；reset
清空历史和输出。

投票器以 `CNN_top/u_output_voter` 实例进入综合，routed netlist 中占 4 LUT、
9 FF，并驱动最终 `fall_alarm` 与 `fall_alarm_valid`。公开单元测试共 4,363 个
确定性/随机周期，逐周期与软件参考模型一致。

## 单级独立实现口径

“仅 CDD”和“仅 CNN”均是从 source file set 中彻底移除另一阶段后的独立综合，
不是把未用逻辑关掉。为保持可独立运行且与完整设计具有相同的外部 100-MHz 到
内部 100-MHz 时钟边界，两者都保留自己的 PLL 和 reset synchronizer。

| 边界 | 包含内容 | total/dynamic/static | 延时 | 总能耗 |
|---|---|---:|---:|---:|
| CDD-only | PLL + CDD，无 CNN/voter | 0.213/0.107/0.106 W | 465.030 us | 6.19 uJ/RDM |
| CNN-only | PLL + CNN，无 CDD/voter | 0.269/0.163/0.106 W | 2.305620 ms | 38.76 uJ/RDM |
| Full accepted | PLL + CDD + CNN + voter | 0.265/0.159/0.105 W | 2.770680 ms | 45.89 uJ/RDM |

三个 total 均包含各自区间内的 device static；两个 standalone total 不能相加，
否则会重复计算 PLL 和静态功耗。层级报告中的 `u_bdd = 0.004 W` 也不是可独立
运行的 CDD 总功耗。完整口径见
[`POWER_ENERGY_BOUNDARY_DEFINITION.md`](reports/manuscript_basis/POWER_ENERGY_BOUNDARY_DEFINITION.md)。

## 快速核验

以下三项只依赖 Python 标准库：

```bash
python algorithm/scripts/voting_reference.py \
  --output examples/voting/voting_vectors.txt \
  --seed 260807 --random-cycles 4096
python algorithm/evaluation/verify_frozen_metrics.py
python reports/manuscript_basis/build_numeric_ledger.py
```

其中第三项会重新解析公开的 Vivado/XSim 证据，核对资源、时序、投票网表、功耗
和准确率，再生成唯一数值台账。

## Vivado 复现

在 Windows `PATH` 中提供指定版本 Vivado 后，从 fresh clone 根目录运行：

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_all.ps1
```

脚本依次新建工程和 IP、执行 voter 单元 XSim、完整路径 XSim、clean synthesis、
implementation、报告导出和 routed voter fan-in 审计。分步命令以及 CDD-only、
CNN-only 的独立工程命令见 [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md)。

## 准确率发布包

[`algorithm/evaluation/`](algorithm/evaluation/) 提供 FP32、per-channel A8/W8、
per-channel A8/W4、per-tensor A8/W8、per-tensor A8/W4 五个冻结 checkpoint，
1,388 条测试清单、预测 CSV、推理重建代码和独立指标核验脚本。实际部署采用
per-output-channel 权重量化；per-tensor 仅为消融。

雷达数据集本体不上传。因此，公开材料可以完整复核 prediction-to-metric；若要从
checkpoint 重新产生 prediction，需由使用者按测试清单中的相对路径提供数据集。
测试清单是词典序而非重建的真实时间序列，所以论文将结果准确命名为
**test-list-stream voted accuracy**。

## 报告与归档

- `reports/golden_vivado_2025.1/`：完整、CDD-only 和 CNN-only 的脱敏报告；
- `reports/manuscript_basis/`：投票审计、重建报告、功耗边界和唯一数值台账；
- `archive/RADAR_FPGA_Vivado2018/`：原 Vivado 2018.3、
  `xc7vx485tffg1157-1` 工程，仅供历史追溯。

每个报告目录的 `REPORT_PROVENANCE.sha256` 同时记录本地 raw report 和公开脱敏
副本的哈希。当前 2025.1 的 DCP、SDF、生成网表、Vivado cache、波形、bitstream
和数据集均不进入 Git；只有明确标注的 2018.3 历史归档保留了当时的 routed DCP
作为来源证据。项目采用 MIT 许可证。
