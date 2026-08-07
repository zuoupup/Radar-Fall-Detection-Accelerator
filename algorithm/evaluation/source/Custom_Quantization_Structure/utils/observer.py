import math
import numpy as np
import torch
import torch.nn as nn
from torch.nn import Module
from torch.quantization.observer import _with_args

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

def pot_quantization(tensor: torch.Tensor, mode='round'):
    log2t = torch.log2(tensor)

    if mode == 'round':
        log2t = (torch.round(log2t) - log2t).detach() + log2t
    elif mode == 'floor':
        log2t = (torch.floor(log2t) - log2t).detach() + log2t
    elif mode == 'random':
        prob = log2t - torch.floor(log2t)  # 小数部分作为向上取整概率
        rand = torch.rand_like(log2t)
        round_up = (rand < prob).float()
        rand_round = torch.floor(log2t) + round_up
        log2t = (rand_round - log2t).detach() + log2t
    else:
        raise ValueError("mode must be 'round', 'floor', or 'random'")

    log2t = torch.clamp(log2t, min=-7, max=0)
    # print(f'权重值为：{2**log2t}')
    return 2 ** log2t


class POTQuantizer(nn.Module):
    def __init__(self, min_exp=-7, max_exp=0, deploy=False):
        """
        Args:
            min_exp (int): 最小支持指数（如 -7 表示 2^-7）
            max_exp (int): 最大支持指数（如 0 表示 2^0）
            deploy (bool): 是否进入部署模式（使用保存的bit控制位）
        """
        super(POTQuantizer, self).__init__()
        self.min_exp = min_exp
        self.max_exp = max_exp
        self.deploy = deploy
        self.saved_exponent = None  # floor(log2)
        self.saved_bit = None       # 1-bit 控制（0表示floor, 1表示ceil）

    def forward(self, tensor: torch.Tensor):
        log2t = torch.log2(tensor)

        if self.deploy:
            # 使用部署模式下的控制位
            if self.saved_exponent is None or self.saved_bit is None:
                raise ValueError("请先调用 `extract_deploy_params(tensor)` 提取部署参数")

            quant_exp = self.saved_exponent + self.saved_bit
            quant_exp = torch.clamp(quant_exp, min=self.min_exp, max=self.max_exp)
            return 2 ** quant_exp

        # 训练模式：使用随机向上/向下 POT 量化
        floor_val = torch.floor(log2t)
        ceil_val = torch.ceil(log2t)

        prob = log2t - floor_val           # 向上量化的概率
        rnd = torch.rand_like(log2t)
        is_ceil = (rnd < prob).float()     # 0: floor, 1: ceil

        quant_exp = floor_val + is_ceil
        quant_exp = torch.clamp(quant_exp, min=self.min_exp, max=self.max_exp)

        # 为保持梯度一致性
        quant_log2t = (quant_exp - log2t).detach() + log2t
        return 2 ** quant_log2t

    def extract_deploy_params(self, tensor: torch.Tensor):
        """
        提取部署所需的指数部分和 1-bit 控制位。
        Args:
            tensor (torch.Tensor): 原始 scale 张量（浮点）
        """
        log2t = torch.log2(tensor)
        floor_val = torch.floor(log2t)
        prob = log2t - floor_val
        bit = (prob >= 0.5).float()  # ceil 概率 >= 0.5 则直接向上

        self.saved_exponent = floor_val
        self.saved_bit = bit

    def get_deploy_params(self):
        """
        返回部署时所需的 (exponent, bit) 两个张量
        """
        return self.saved_exponent, self.saved_bit



class ObserverBase(Module):

    min_val: torch.Tensor
    max_val: torch.Tensor

    def __init__(self,
                 quant_min=None,
                 quant_max=None,
                 per_channel: bool = False ,
                 symmetry: bool = True,
                 ch_axis=-1,
                 pot_scale=True,
                #  adap_pot_scale = True,
                 eps=torch.finfo(torch.float32).eps,
                 factory_kwargs=None):
        super(ObserverBase, self).__init__()
        self.quant_min = quant_min
        self.quant_max = quant_max
        self.per_channel = per_channel
        self.symmetry = symmetry
        self.ch_axis = ch_axis
        self.pot_scale = pot_scale
        # self.adap_pot_scale = adap_pot_scale
        self.eps = torch.tensor(eps)
        self.register_buffer("min_val", torch.tensor(float("inf")))
        self.register_buffer("max_val", torch.tensor(float("-inf")))

    def forward(self, x):
        pass

    def _calculate_qparams(self, min_val, max_val):
        quant_min, quant_max = self.quant_min, self.quant_max
        min_val_neg = torch.min(min_val, torch.zeros_like(min_val))
        max_val_pos = torch.max(max_val, torch.zeros_like(max_val))

        device = min_val_neg.device
        scale = torch.ones(min_val_neg.size(), dtype=torch.float32, device=device)
        zero_point = torch.zeros(min_val_neg.size(), dtype=torch.float32, device=device)

        if self.symmetry:
            max_val_pos = torch.max(-min_val_neg, max_val_pos)
            scale = max_val_pos / (float(quant_max - quant_min) / 2)
            scale = torch.max(scale, self.eps)
            zero_point = zero_point
        else:
            scale = (max_val - min_val) / float(quant_max - quant_min)
            scale = torch.where(scale > self.eps, scale, torch.ones_like(scale))
            zero_point = (-1 * min_val / scale).round()

        if len(scale.shape) == 0:
            scale = torch.tensor([float(scale)], dtype=scale.dtype, device=device)
        if len(zero_point.shape) == 0:
            zero_point = torch.tensor(
                [int(zero_point)], dtype=zero_point.dtype, device=device
            )

        return scale, zero_point

    def calculate_qparams(self,mode=None):
        scale, zero_point = self._calculate_qparams(self.min_val, self.max_val)
        # if self.adap_pot_scale:
        #     scale = adap_pot_quantization(scale)
        if self.pot_scale:
            if mode == 0:  # 普通卷积
                # scale = adap_scale(scale)
                # scale = pot_quantization(scale)
                self.pot_quantizer = POTQuantizer()
                scale = self.pot_quantizer(scale)
            elif mode == 1:  # 逐深度卷积
                scale = pot_quantization(scale)
                self.pot_quantizer = POTQuantizer()
                scale = self.pot_quantizer(scale)

        return scale, zero_point

    with_args = classmethod(_with_args)



class MinMaxObserver(ObserverBase):
    def __init__(self,
                 quant_min=None,
                 quant_max=None,
                 per_channel=False,
                 symmetry=False,
                 ch_axis=-1,
                 pot_scale=True,
                #  adap_pot_scale = True,
                 eps=torch.finfo(torch.float32).eps,
                 factory_kwargs=None):
        super(MinMaxObserver, self).__init__(
            quant_min = quant_min,
            quant_max = quant_max,
            per_channel = per_channel,
            symmetry = symmetry,
            ch_axis = ch_axis,
            pot_scale = pot_scale,
            # adap_pot_scale = adap_pot_scale,
            factory_kwargs = factory_kwargs,
            eps = eps
            )

    def forward(self, x_orig):
        if x_orig.numel() == 0:
            return x_orig
        x = x_orig.to(self.min_val.dtype)
        if self.ch_axis == -1:
            min_val_cur, max_val_cur = torch.aminmax(x)
        else:
            x_dim = x.size()
            new_axis_list = [i for i in range(len(x_dim))]
            new_axis_list[self.ch_axis] = 0
            new_axis_list[0] = self.ch_axis
            y = x.permute(new_axis_list)
            y = y.to(self.min_val.dtype)
            y = torch.flatten(y, start_dim=1)
            min_val_cur, max_val_cur = torch.aminmax(y, dim=1)
        self.min_val = torch.min(self.min_val, min_val_cur)
        self.max_val = torch.max(self.max_val, max_val_cur)

        return x


class EMAMinMaxObserver(ObserverBase):
    def __init__(self,
                 quant_min=None,
                 quant_max=None,
                 per_channel=False,
                 symmetry = False,
                 ch_axis=-1,
                 pot_scale=False,
                #  adap_pot_scale = False,
                 eps=torch.tensor(torch.finfo(torch.float32).eps),
                 ema_ratio=0.9,
                 factory_kwargs=None):
        super(EMAMinMaxObserver, self).__init__(
            quant_min = quant_min,
            quant_max = quant_max,
            per_channel = per_channel,
            symmetry = symmetry,
            ch_axis = ch_axis,
            pot_scale = pot_scale,
            # adap_pot_scale = adap_pot_scale,
            eps = eps,
            factory_kwargs =factory_kwargs
            )

        self.ema_ratio = ema_ratio

    def forward(self, x_orig):
        if x_orig.numel() == 0:
            return x_orig
        x = x_orig.to(self.min_val.dtype)
        if self.ch_axis == -1:
            min_val_cur, max_val_cur = torch.aminmax(x)
        else:
            x_dim = x.size()
            new_axis_list = [i for i in range(len(x_dim))]  # noqa: C416
            new_axis_list[self.ch_axis] = 0
            new_axis_list[0] = self.ch_axis
            y = x.permute(new_axis_list)
            y = y.to(self.min_val.dtype)
            y = torch.flatten(y, start_dim=1)
            min_val_cur, max_val_cur = torch.aminmax(y, 1)

        if self.max_val.numel() <= 1 and self.max_val.isinf():
            self.min_val = min_val_cur
            self.max_val = max_val_cur
        else:
            self.min_val = self.min_val * self.ema_ratio + min_val_cur * (1.0 - self.ema_ratio)
            self.max_val = self.max_val * self.ema_ratio + max_val_cur * (1.0 - self.ema_ratio)
        return x

class LSQObserver(ObserverBase):
    def __init__(self,
                 quant_min=None,
                 quant_max=None,
                 per_channel=False,
                 symmetry=False,
                 ch_axis=-1,
                 pot_scale=False,
                #  adap_pot_scale = False,
                 eps=torch.finfo(torch.float32).eps,
                 factory_kwargs=None):
        super(LSQObserver, self).__init__(
            quant_min = quant_min,
            quant_max = quant_max,
            per_channel = per_channel,
            symmetry = symmetry,
            ch_axis = ch_axis,
            pot_scale = pot_scale,
            # adap_pot_scale = adap_pot_scale,
            factory_kwargs = factory_kwargs,
            eps = eps
            )

        self.tensor_norm = None

    def forward(self, x_orig):
        if x_orig.numel() == 0:
            return x_orig
        x = x_orig.to(self.min_val.dtype)
        if self.ch_axis == -1:
            self.tensor_norm = x.abs().mean()
            self.min_val, self.max_val = torch._aminmax(x)
        else:
            # compute channel-wise mean
            x_dim = x.size()
            new_axis_list = [i for i in range(len(x_dim))]
            new_axis_list[self.ch_axis] = 0
            new_axis_list[0] = self.ch_axis
            y = x.permute(new_axis_list)
            y = torch.flatten(y, start_dim=1)
            self.tensor_norm = y.abs().mean(1)
            self.min_val, self.max_val = torch._aminmax(y, 1)

        return x

    def calculate_qparams(self):
        scale = 2 * self.tensor_norm / math.sqrt(self.quant_max)
        zero_point = torch.zeros_like(self.tensor_norm)
        if not self.symmetry:
            zero_point = self.quant_min - torch.round(self.min_val / scale)
        return scale, zero_point

class PercentileObserver(ObserverBase):
    def __init__(self,
                 quant_min=None,
                 quant_max=None,
                 per_channel=False,
                 symmetry = False,
                 ch_axis=-1,
                 pot_scale=False,
                #  adap_pot_scale = False,
                 eps=torch.tensor(torch.finfo(torch.float32).eps),
                 percent=0.97,
                 ema_ratio=0.9,
                 factory_kwargs=None):
        super(PercentileObserver, self).__init__(
            quant_min = quant_min,
            quant_max = quant_max,
            per_channel = per_channel,
            symmetry = symmetry,
            ch_axis = ch_axis,
            pot_scale = pot_scale,
            # adap_pot_scale = adap_pot_scale,
            eps = eps,
            factory_kwargs =factory_kwargs
            )

        self.ema_ratio = ema_ratio
        self.percent = percent

    def forward(self, x_orig):
        if x_orig.numel() == 0:
            return x_orig
        x = x_orig.to(self.min_val.dtype)
        if self.ch_axis == -1:
            min_val_cur = torch.quantile(x, 1-self.percent)
            max_val_cur = torch.quantile(x, self.percent)
        else:
            # x_dim = x.size()
            # new_axis_list = [i for i in range(len(x_dim))]  # noqa: C416
            # new_axis_list[self.ch_axis] = 0
            # new_axis_list[0] = self.ch_axis
            # y = x.permute(new_axis_list)
            # y = y.to(self.min_val.dtype)
            # y = torch.flatten(y, start_dim=1)
            # min_val_cur, max_val_cur = torch.aminmax(y, 1)
            pass
        self.min_val = torch.min(self.min_val, min_val_cur)
        self.max_val = torch.max(self.max_val, max_val_cur)
        # if self.max_val.numel() <= 1 and self.max_val.isinf():
        #     self.min_val = min_val_cur
        #     self.max_val = max_val_cur
        # else:
        #     self.min_val = self.min_val * self.ema_ratio + min_val_cur * (1.0 - self.ema_ratio)
        #     self.max_val = self.max_val * self.ema_ratio + max_val_cur * (1.0 - self.ema_ratio)
        return x