# qdenshiftconv1d.py
# ------------------------------------------------------------
# Dense‑Shift‑QAT 版 1‑D 卷积，兼容 MQBench layer_config
# ------------------------------------------------------------
import torch
import torch.nn as nn
import torch.nn.functional as F

# ---------- 1. STE 开关函数 ----------
class _STE(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x):
        return (x >= 0.5).float()
    @staticmethod
    def backward(ctx, g):
        return g


# ---------- 2. Dense‑Shift 基类 ----------
class DenseShiftConv1d(nn.Module):
    r"""
    权重格式：q_w = sign * 2^S
             sign ∈ {‑1, +1}, S ∈ {0, 1, …, T‑1}
    梯度：按论文 √(S+1)/(2^S) 缩放
    """
    def __init__(self, in_channels, out_channels, kernel_size, T_val,
                 stride=1, padding=0, dilation=1, groups=1,
                 bias=True, low_var_init_std=1e-3):
        super().__init__()
        self.in_channels  = in_channels
        self.out_channels = out_channels
        self.kernel_size  = (kernel_size,) if isinstance(kernel_size, int) else tuple(kernel_size)
        self.stride, self.padding, self.dilation = stride, padding, dilation
        self.groups, self.T_val = groups, T_val
        shape = (out_channels, in_channels // groups, *self.kernel_size)

        # T 位 scale bit (0/1)
        self.w_scale_bits = nn.ParameterList([
            nn.Parameter(torch.empty(shape)) for _ in range(T_val)
        ])
        # 1 位 sign bit (0/1 → ±1)
        self.w_sign_bit = nn.Parameter(torch.empty(shape))

        self.bias = nn.Parameter(torch.zeros(out_channels)) if bias else None
        self.low_var_init_std = low_var_init_std
        self.reset_parameters()

        self._S_cache = None               # forward 时保存 S
        self._register_grad_hook()         # 注册梯度缩放

    def reset_parameters(self):
        for p in self.w_scale_bits:
            nn.init.normal_(p, 0.0, self.low_var_init_std)
        nn.init.normal_(self.w_sign_bit, 0.0, self.low_var_init_std)
        if self.bias is not None:
            nn.init.zeros_(self.bias)

    # ---------- 量化权重 ----------
    def _calc_S(self):
        """多位累加得到 S(x)"""
        S = torch.zeros_like(self.w_scale_bits[0])
        for bit in self.w_scale_bits:
            S = _STE.apply(bit) * (S + 1.0)
        return S

    def _register_grad_hook(self):
        def hook_fn(grad):
            if self._S_cache is None:
                return grad
            S = self._S_cache.detach()
            scale = torch.pow(2.0, S)
            factor = torch.sqrt(S + 1.0) / (scale + 1e-9)
            return grad * factor
        self.w_sign_bit.register_hook(hook_fn)

    def _quant_weight(self):
        self._S_cache = self._calc_S()
        sign  = 2.0 * _STE.apply(self.w_sign_bit) - 1.0
        scale = torch.pow(2.0, self._S_cache)
        return sign * scale

    # ---------- 前向 ----------
    def forward(self, x):
        q_w = self._quant_weight()
        return F.conv1d(x, q_w, self.bias,
                        stride=self.stride,
                        padding=self.padding,
                        dilation=self.dilation,
                        groups=self.groups)

    def extra_repr(self) -> str:
        ks = self.kernel_size[0]
        return (f'in={self.in_channels}, out={self.out_channels}, '
                f'ks={ks}, stride={self.stride}, pad={self.padding}, '
                f'groups={self.groups}, T={self.T_val}, '
                f'bias={self.bias is not None}')


# ---------- 3. MQBench 兼容包装 ----------
class QDenseShiftConv1d(DenseShiftConv1d):
    """
    * 激活端：沿用 MQBench 的 FakeQuant（来自 layer_config.input_quant）
    * 权重端：Dense‑Shift 自行量化，不再走 weight_quant
    * 偏置端：保持浮点或手动量化（通常 int32）
    """
    def __init__(self, *ds_args, layer_config=None, **ds_kwargs):
        super().__init__(*ds_args, **ds_kwargs)          # 初始化 Dense‑Shift
        self.qconfig = layer_config
        # 只保留激活量化
        self.act_quant = layer_config.input_quant() if layer_config else (lambda x: x)

    # forward 增加激活量化
    def forward(self, x):
        x = self.act_quant(x)
        return super().forward(x)

    # -------- from_float，用于 prepare_fx/qat_fx 替换 --------
    @classmethod
    def from_float(cls, mod):
        """
        `mod` 是浮点 nn.Conv1d，需提前附加 mod.T_val & mod.qconfig
        """
        qlayer = cls(
            in_channels = mod.in_channels,
            out_channels= mod.out_channels,
            kernel_size = mod.kernel_size[0],
            stride      = mod.stride[0],
            padding     = mod.padding[0],
            dilation    = mod.dilation[0],
            groups      = mod.groups,
            bias        = mod.bias is not None,
            T_val       = mod.T_val,
            layer_config= mod.qconfig
        )
        # 可选：复制浮点权重做 warm‑start
        if hasattr(mod, 'weight'):
            qlayer.w_sign_bit.data.copy_(torch.sign(mod.weight).add(1).div_(2))  # 近似 sign
            with torch.no_grad():
                abs_w = torch.abs(mod.weight).clamp_(min=1e-8)
                S     = torch.round(torch.log2(abs_w))
                S.clamp_(min=0, max=qlayer.T_val - 1, out=S)
                # 把 S 写回 bit‑list
                for bit_idx in range(qlayer.T_val):
                    mask = ((S + 1 - bit_idx).clamp_(min=0., max=1.)).float()
                    qlayer.w_scale_bits[bit_idx].data.copy_(mask)
        if mod.bias is not None:
            qlayer.bias.data.copy_(mod.bias)
        return qlayer
