# 雷达连续跌倒检测加速器

> **v1.0.0 版本。** 修正后的 accelerator core 已通过 XSim 和 post-route
> 内部时序检查，功耗为 0.265 W；板级 I/O 约束和 bitstream 已明确排除在本次
> 发布范围之外。

本项目整理了两级连续跌倒检测加速器的算法到 RTL 资料：CDD 首先计算 16 帧雷达
RDM 的质心位移，只在触发后启动 group-wise 量化的 Light-STNet。

本仓库是论文 *A Robust Radar Accelerator for Continuous Fall Detection via
Centroid-Guided Activation and Group-wise Quantized Spatio-Temporal CNN* 的
配套开源资料；作者已确认接受审稿期间公开仓库的风险。

## 当前核验结论

| 项目 | 结论 |
|---|---|
| CDD -> trigger -> Light-STNet 完整功能回归 | 通过：单次触发、遍历全部网络状态、输出有符号 int8 `-6`（`0xFA`），有效处理总延迟 2.77084 ms |
| ROM 参数打包 | 通过：重建的 COE 与部署参数逐字节一致 |
| `PINGPONG_RAM` | 已在发布副本中修正为 8 bit x 775（地址 0--774），功能回归通过 |
| 修正源码的全新 Vivado XSim | 通过：单次触发、全部状态、输出 `0xFA`；CDD/NN/全路径延迟分别为 0.465031/2.305620/2.770671 ms |
| 修正源码的内部时序 | 通过：setup WNS/TNS 0.000/0.000 ns，hold WHS 0.021 ns，pulse WPWS 3.000 ns，失败端点均为 0 |
| 修正源码的 Vivado 功耗 | 0.265 W：dynamic 0.160 W、device static 0.105 W；为包含 0.103 W PLL 的 Low-confidence vectorless 估算 |
| 选定发布功耗 | 0.265 W；对应修正源码且内部时序通过 |
| ZC702 bitstream | 不在本次 accelerator-core 发布范围内 |

现有 0.268 W 报告对应普通 route 结果，setup 时序为
`WNS = -0.625 ns`、`TNS = -19.583 ns`，有 121 个失败端点。相同设计经
post-route physical optimization 后时序通过（`WNS = 0.004 ns`），但功耗为
0.269 W。更关键的是，这两个历史结果都使用了迁移错误的 32 bit x 128 深度
`PINGPONG_RAM`。修正为 8 bit x 775 后，新的时序通过实现报告为 0.265 W，而不是
0.268 W。因此本仓库采用 0.265 W 作为修正源码的发布结果，不会把历史 0.268 W
替换进来，详细证据见
[`AUDIT_REPORT.md`](AUDIT_REPORT.md)。

## 输入与配置

一次 accelerator decision 使用 16 个单路 RDM，每帧为 62 x 50 个无符号 8-bit
采样。CDD 的幅度阈值为 85、有效帧至少含 100 个有效 bin，且仅当按时间排序的
质心位移严格大于 7 个 range bin 时触发。网络通道为
`[[1, 4, 8, 16, 32], [32, 32, 32]]`，硬件参数采用 A8/W4、12-bit 有符号融合
bias 和 3-bit 移位量化尺度。

历史原始工程另存于
[`archive/RADAR_FPGA_Vivado2018/`](archive/RADAR_FPGA_Vivado2018/)：
它是此前运行的 Vivado 2018.3 / `xc7vx485tffg1157-1` 工程归档。其
0.302 W 历史报告与本仓库选定的 Vivado 2025.1 级联金标准 0.265 W 分开保存，
不得混写或互相替换。

## 已验证的功能复现

测试环境为 Python 3.6.8 和 Icarus Verilog 12.0；Python 部分仅使用标准库：

```bash
IVERILOG=/path/to/iverilog VVP=/path/to/vvp \
  bash fpga/scripts/run_portable_sim.sh
```

该命令会重建 ROM、执行完整 RTL 回归，并核验输入/参数 SHA-256、CDD 触发、网络
状态和最终输出。Vivado 的干净重建命令和严格门槛见
[`REPRODUCIBILITY.md`](REPRODUCIBILITY.md)。

## 功耗口径

历史 0.268 W 是 Vivado 对完整 routed design（含 PLL）的 total on-chip power
估算，不是板级实测，也不是 workload-averaged power。报告未使用 VCD/SAIF，采用
vectorless/default activity，置信度为 Low；其中 dynamic 为 0.162 W，device
static 为 0.106 W。干净重跑得到 0.265 W，其中 dynamic 为 0.160 W、device
static 为 0.105 W；该 3 mW 差异被如实保留，没有人为调整。论文中的 0.302 W
是单独保留的保守比较值，不能与 Vivado 重跑值混写、取平均或互相替换。

## 已知限制

- 原始数据集、与当前导出参数严格匹配的训练 checkpoint，以及历史
  Python/PyTorch/CUDA 精确环境未能形成可核验的公开包，因此不宣称完整复现训练。
- 本仓库采用 MIT 许可证；原 CNN2D 仓库的 MIT 声明已原样保留。
- 自定义量化实现及其 QAT 调度脚本不进入公开仓库；仅发布网络定义、已导出的硬件
  参数和独立验证脚本。
- 本次按 accelerator-core 范围发布，不宣称板级引脚约束或可直接下载的 bitstream；
  NSTD-1、UCIO-1 和 TIMING-18 仍原样保留在实现报告中。

项目联系：GitHub 用户 [`@zuoupup`](https://github.com/zuoupup)。
