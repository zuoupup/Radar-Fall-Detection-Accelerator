# 雷达连续跌倒检测加速器

本仓库是论文 *A Robust Radar Accelerator for Continuous Fall Detection via
Centroid-Guided Activation and Per-Channel Quantized Spatio-Temporal CNN* 的
配套实现，包含 CDD 前端、Light-STNet 加速器、可复现 Vivado 工程脚本、测试平台
和实现报告。

修改稿中的 FPGA 数据统一来自 Vivado 2025.1 build 6140274 在 ZC702
（`xc7z020clg484-1`）上的 100-MHz 全新重建。历史 Vivado 2018.3/Virtex-7
工程仅保存在 [`archive/RADAR_FPGA_Vivado2018/`](archive/RADAR_FPGA_Vivado2018/)
用于追溯，不参与修改稿的任何 FPGA 数值。

## 已核验实现结果

| 项目 | 结果 |
|---|---:|
| 资源 | 6,460 LUT；6,101 FF；7.5 BRAM；7 DSP；1 PLL |
| 100-MHz routed timing | WNS +0.034 ns；WHS +0.048 ns；WPWS 3.000 ns；失败端点为 0 |
| 完整路径延时 | 2.770680 ms/16-RDM accepted decision |
| 完整路径功耗 | 0.265 W total = 0.159 W dynamic + 0.105 W device static |
| 完整路径能耗 | 45.89 uJ/RDM |
| 路径加权平均 | `p = 3439/8055` 时为 23.14 uJ/RDM |
| 模型准确率 | 浮点 99.71%；部署 A8/W4 per-channel 99.43% |

准确率沿用论文原有评估结果；FPGA 重建只更新实现指标，不改变网络评估协议。
功耗为未使用 VCD/SAIF 的 post-route vectorless Vivado 估算，置信度为 **Low**，
并非板级实测值。

当前发布边界是 accelerator core。由于没有可靠的板级 LOC、IOSTANDARD 和外部
I/O delay，报告保留 NSTD-1、UCIO-1 和 TIMING-18，本仓库不宣称可直接下载的
bitstream。

## 处理边界

CDD-only 与 CNN-only 都从源文件集合中移除了另一算法阶段，并各自保留 PLL 和
reset synchronizer，以构成可独立运行且外部时钟口径一致的工程。

| 边界 | 包含内容 | total/dynamic/static | 延时 | 能耗 |
|---|---|---:|---:|---:|
| CDD-only | PLL + CDD | 0.213/0.107/0.106 W | 0.465030 ms | 6.19 uJ/RDM |
| CNN-only | PLL + Light-STNet | 0.269/0.163/0.106 W | 2.305620 ms | 38.76 uJ/RDM |
| 完整 accepted path | PLL + CDD + Light-STNet + final decision logic | 0.265/0.159/0.105 W | 2.770680 ms | 45.89 uJ/RDM |

两个 standalone total 不能相加，否则会重复计算 PLL 和 device static。负载平均
使用 CDD-only 表示拒绝路径、完整路径表示接受路径：

```text
[4616 × 99.05139 + 3439 × 734.23020] / (8055 × 16)
= 23.13966 uJ/RDM ≈ 23.14 uJ/RDM
```

完整定义见 [`POWER_ENERGY_BOUNDARY_DEFINITION.md`](reports/manuscript_basis/POWER_ENERGY_BOUNDARY_DEFINITION.md)
和 [`CALCULATION_LEDGER.md`](reports/manuscript_basis/CALCULATION_LEDGER.md)。

## 快速核验与 Vivado 复现

仅依赖 Python 标准库的数值审计会重新解析已发布报告和事件文件，并重建计算台账：

```bash
python reports/manuscript_basis/build_numeric_ledger.py
```

便携 RTL 回归还需要 Icarus Verilog：

```bash
IVERILOG=/path/to/iverilog VVP=/path/to/vvp \
  bash fpga/scripts/run_portable_sim.sh
```

在 Windows `PATH` 中提供指定版本 Vivado 后，从 fresh clone 根目录运行：

```powershell
PowerShell -ExecutionPolicy Bypass -File fpga/scripts/run_all.ps1
```

脚本会新建工程和 IP，执行单元与完整路径仿真、综合、布线实现、报告导出和发布
门禁。分步命令以及 CDD-only、CNN-only 工程见
[`REPRODUCIBILITY.md`](REPRODUCIBILITY.md)。

## 目录与许可

- `algorithm/`：网络定义、导出参数和评估辅助材料；
- `fpga/`：RTL、testbench、约束、存储初始化文件和 Tcl 流程；
- `reports/golden_vivado_2025.1/`：脱敏后的完整与单级实现报告；
- `reports/manuscript_basis/`：实现审计和数值台账；
- `archive/RADAR_FPGA_Vivado2018/`：历史 Virtex-7 工程，不参与修改稿结果。

当前 2025.1 DCP/SDF/网表、Vivado cache、波形、bitstream 和雷达数据集不进入
Git。本项目采用 MIT 许可证。
