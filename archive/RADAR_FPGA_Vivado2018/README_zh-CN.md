# 原始 Vivado 2018.3 工程归档

本目录是桌面
`C:\Users\10549\Desktop\RADAR_FPGA_Vivado2018\CNN2D`
工程的精简归档副本，即此前运行的 **original Vivado 2018.3 project
targeting `xc7vx485tffg1157-1`**。请使用 Vivado 2018.3 打开
[`CNN2D/CNN2D.xpr`](CNN2D/CNN2D.xpr)；综合顶层为 `CNN_top`，仿真顶层
为 `tb_CNN2D`，实现时钟约束为 100 MHz。

归档的 2018.3 routed 报告给出 WNS +0.668 ns、WHS +0.064 ns，以及
0.302 W total on-chip power（dynamic 0.058 W、device static 0.243 W）。
该功耗是未使用 VCD/SAIF 的 Low-confidence vectorless 估算，不是板上实测，
也不能替换或混入当前仓库 Vivado 2025.1 修正源码的级联金标准 **0.265 W**。

归档保留 XPR、当前工作树 RTL/测试平台、XDC、XCI、COE/MIF、参考数据、
PythonDV、综合/实现报告和 DCP。原桌面工作树当时存在未提交修改；这些工程相关
文件按 2026-08-07 的现状纳入，原目录未被提交、重置、清理或修改 remote。
嵌套 `.git`、本地 `.venv`、Vivado 缓存、可再生 IP HDL 和仿真工作目录未上传。
详细来源和哈希见 [英文说明](README.md)。
