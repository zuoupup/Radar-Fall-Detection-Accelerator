import torch
from .quantize_base import QuantizeBase
from Custom_Quantization_Structure.utils.util import (
    _quantize_per_channel,
    _quantize_per_tensor,
    oneadder_sparse_5to4bit_per_channel
)

from torch.autograd import Function


class OneadderFunction(Function):
    @staticmethod
    def forward(ctx, input, scale, zero_point, ch_axis, q_min, q_max):

        return oneadder_sparse_5to4bit_per_channel(input, scale, zero_point, ch_axis, q_min, q_max)


    @staticmethod
    def backward(ctx, grad_output):
        return grad_output, None, None, None, None, None


class Oneadder_Quantize(QuantizeBase):

    def __init__(self, observer):
        super(Oneadder_Quantize, self).__init__(observer)
        self.register_buffer('scale', torch.tensor([1.0], dtype=torch.float))
        self.register_buffer('zero_point', torch.tensor([0], dtype=torch.int))

    def forward(self, X):
        if self.statistics_enabled[0] == 1:
            # .detach(): requires_grad = False
            self.observer(X.detach())

        if self.getscale_enabled[0] == 1:
            _scale, _zero_point = self.calculate_qparams()
            _scale, _zero_point = _scale.to(self.scale.device), _zero_point.to(self.zero_point.device)
            # per_channel & per_layer
            if self.is_per_channel:
                self.scale.resize_(_scale.shape)
                self.zero_point.resize_(_zero_point.shape)
            self.scale.copy_(_scale)
            self.zero_point.copy_(_zero_point)

        if self.quant_enabled[0] == 1:
            if self.is_per_channel:
                X = OneadderFunction.apply(
                    X, self.scale, self.zero_point, self.ch_axis,
                    self.quant_min, self.quant_max)
            else:
                X = _quantize_per_tensor(
                    X, self.scale, self.zero_point,
                    self.quant_min, self.quant_max)

        return X

    def extra_repr(self):
        return 'quant_min={}, quant_max={}, per_channel={}, symmetry={} ' \
               'scale={}, zero_point={}'.format(
                   self.quant_min, self.quant_max,
                   self.is_per_channel, self.is_symmetry, self.scale if self.ch_axis == -1 else 'List',
                   self.zero_point if self.ch_axis == -1 else 'List')

    def _load_from_state_dict(self, state_dict, prefix, local_metadata, strict,  missing_keys, unexpected_keys, error_msgs):

        local_state = ['scale', 'zero_point']
        for name in local_state:
            key = prefix + name
            if key in state_dict:
                val = state_dict[key]
                if name == 'scale':
                    self.scale.resize_(val.shape)
                else:
                    assert name == 'zero_point'
                    self.zero_point.resize_(val.shape)

                if torch.jit.is_scripting():
                    if name == 'scale':
                        self.scale.copy_(val)
                    else:
                        assert name == 'zero_point'
                        self.zero_point.copy_(val)
            elif strict:
                missing_keys.append(key)
        super(Oneadder_Quantize, self)._load_from_state_dict(state_dict, prefix, local_metadata, strict,  missing_keys, unexpected_keys, error_msgs)