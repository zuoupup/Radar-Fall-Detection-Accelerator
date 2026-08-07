import math
import torch
from .quantize_base import QuantizeBase
from torch.nn import Parameter
# from quant_network.utils.util import (
#     _quantize_per_channel,
#     _quantize_per_tensor,
#     _dequantize_per_channel,
#     _dequantize_per_tensor,
#     FunLSQ, NoisyLSQ
# )

from Custom_Quantization_Structure.utils.util import (
    _quantize_per_channel,
    _quantize_per_tensor,
    _dequantize_per_channel,
    _dequantize_per_tensor,
    FunLSQ
)


def grad_scale(x, scale):
    y = x
    y_grad = x * scale
    return (y - y_grad).detach() + y_grad

def _quantize_lsq_per_tensor(x, scale, zero_point, quant_min, quant_max, grad_factor):
    scale = grad_scale(scale, grad_factor)
    zero_point = grad_scale(zero_point, grad_factor)
    x = x / scale + zero_point
    x = (x.round() - x).detach() + x
    x = torch.clamp(x, quant_min, quant_max)
    x = (x - zero_point) * scale
    return x

def _quantize_lsq_per_channel(x, scale, zero_point, ch_axis, quant_min, quant_max, grad_factor):
    zero_point = (zero_point.round() - zero_point).detach() + zero_point
    new_shape = [1] * len(x.shape)
    new_shape[ch_axis] = x.shape[ch_axis]
    scale = grad_scale(scale, grad_factor).reshape(new_shape)
    zero_point = grad_scale(zero_point, grad_factor).reshape(new_shape)
    x = x / scale + zero_point
    x = (x.round() - x).detach() + x
    x = torch.clamp(x, quant_min, quant_max)
    x = (x - zero_point) * scale
    return x


class LSQFixedQuantize(QuantizeBase):

    def __init__(self, observer, scale=1.0, zero_point=0.0):
        super(LSQFixedQuantize, self).__init__(observer)
        self.scale = Parameter(torch.tensor([scale]), requires_grad=True)
        self.zero_point = Parameter(torch.tensor([zero_point]), requires_grad=False)
        self.eps = torch.tensor([torch.finfo(torch.float32).eps])

    def forward(self, X):
        if self.statistics_enabled[0] == 1:
            self.observer(X.detach())

        if self.getscale_enabled[0] == 1:
            _scale, _zero_point = self.calculate_qparams()
            _scale, _zero_point = _scale.to(self.scale.device), _zero_point.to(self.zero_point.device)
            # per_channel & per_layer
            if self.is_per_channel:
                self.scale.data = torch.ones_like(_scale)
                self.zero_point.data = torch.zeros_like(_zero_point.float())
            self.scale.data.copy_(_scale)
            self.zero_point.data.copy_(_zero_point)
            # self.scale.data.copy_(2 * X.abs().mean() / math.sqrt(self.quant_max))
        else:
            self.scale.data.abs_()
            self.scale.data.clamp_(min=self.eps.item())

        if self.quant_enabled[0] == 1:

            if self.is_symmetry:
                self.zero_point.data.zero_()
            else:
                # asymmetric
                self.zero_point.data.clamp_(self.quant_min, self.quant_max).float()

            if self.is_per_channel:
                grad_factor = 1.0 / (X.numel() / X.shape[self.ch_axis] * self.quant_max) ** 0.5
                X = _quantize_lsq_per_channel(
                    X, self.scale, self.zero_point, self.ch_axis,
                    self.quant_min, self.quant_max, grad_factor)
            else:
                grad_factor = 1.0 / (X.numel() * self.quant_max) ** 0.5
                # method 1
                X = _quantize_lsq_per_tensor(
                    X, self.scale, self.zero_point,
                    self.quant_min, self.quant_max, grad_factor)

        return X

    def extra_repr(self):
        return 'quant_min={}, quant_max={}, per_channel={}, symmetry={} ' \
               'scale={}, zero_point={}'.format(
                   self.quant_min, self.quant_max,
                   self.is_per_channel, self.is_symmetry, self.scale.item() if self.ch_axis == -1 else 'List',
                   self.zero_point.item() if self.ch_axis == -1 else 'List')
