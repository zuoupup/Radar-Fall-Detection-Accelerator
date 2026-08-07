import torch
from .quantize_base import QuantizeBase
from Custom_Quantization_Structure.utils.observer import MinMaxObserver

class DenseShiftQuantize(QuantizeBase):
    """DenseShift量化实现，继承自QuantizeBase"""

    def __init__(self, observer=None, T_val=4):
        """
        初始化DenseShift量化器

        参数:
            observer: 观察器对象，用于收集统计信息
            T_val: DenseShift的T值，控制量化精度
        """
        # 使用MinMaxObserver作为默认观察器
        observer = observer or MinMaxObserver(
            quant_min=0,
            quant_max=255,
            per_channel=False,
            symmetry=False
        )
        super(DenseShiftQuantize, self).__init__(observer)

        self.T_val = T_val
        self.register_buffer('scale', torch.tensor([1.0], dtype=torch.float))
        self.register_buffer('shift', torch.tensor([0], dtype=torch.int))

        # DenseShift参数
        self.sign = None
        self.scales = None
        self._init = False
        self._register_hooks()

    def _register_hooks(self):
        """注册梯度钩子，处理DenseShift的梯度缩放"""
        def hook_fn(grad):
            if hasattr(self, 'shift') and self.shift is not None:
                shift_detached = self.shift.detach()
                scaling_factor = torch.sqrt(shift_detached + 1.0) / (2.0 ** shift_detached + 1e-9)
                return grad * scaling_factor
            return grad

        if self.sign is not None:
            self.sign.register_hook(hook_fn)

    def _lazy_init(self, X):
        """延迟初始化DenseShift参数"""
        dev = X.device
        self.sign = torch.nn.Parameter(torch.zeros_like(X))
        self.scales = torch.nn.ParameterList([
            torch.nn.Parameter(torch.zeros_like(X)) for _ in range(self.T_val)
        ])

        # 初始化参数
        with torch.no_grad():
            self.sign.copy_((X >= 0).float() * 0.9 + 0.05)
            for i in range(self.T_val):
                self.scales[i].copy_(-float(i + 1))

        self._init = True

    def _calculate_shift(self):
        """计算DenseShift的shift值"""
        shift = torch.zeros_like(self.sign)
        for scale in self.scales:
            shift = (scale >= 0.5).float() * (shift + 1.0)
        return shift

    def forward(self, X):
        """前向传播函数"""
        # 观察器更新
        if self.statistics_enabled[0] == 1:
            self.observer(X.detach())

        # 计算量化参数
        if self.getscale_enabled[0] == 1:
            if not self._init:
                self._lazy_init(X)

            self.shift = self._calculate_shift()
            self.scale.fill_(2.0 ** self.shift.mean().item())

        # 应用DenseShift量化
        if self.quant_enabled[0] == 1:
            X = self._quantize_denseshift(X)

        return X

    def _quantize_denseshift(self, X):
        """应用DenseShift量化"""
        # 调整参数形状以匹配输入
        if self.is_per_channel:
            new_shape = [1] * len(X.shape)
            new_shape[self.ch_axis] = X.shape[self.ch_axis]
            sign = self.sign.reshape(new_shape)
            shift = self.shift.reshape(new_shape)
            scale = self.scale.reshape(new_shape)
        else:
            sign = self.sign
            shift = self.shift
            scale = self.scale

        # 计算符号和缩放因子
        sign_q = 2.0 * (sign >= 0.5).float() - 1.0  # 将[0,1]映射到[-1,1]
        shift_scale = torch.pow(2.0, shift)

        # 应用量化
        x_quant = sign_q * shift_scale * X

        # 裁剪到量化范围
        x_quant = torch.clamp(x_quant, self.quant_min, self.quant_max)

        return x_quant

    def extra_repr(self):
        """额外的字符串表示"""
        return f'T_val={self.T_val}, scale={self.scale.item()}, shift={self.shift.item()}'