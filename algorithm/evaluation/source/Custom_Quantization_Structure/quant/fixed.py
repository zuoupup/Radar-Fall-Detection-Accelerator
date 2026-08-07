import torch
from .quantize_base import QuantizeBase
from Custom_Quantization_Structure.utils.util import (
    _quantize_per_channel,
    _quantize_per_tensor,
)
from Custom_Quantization_Structure.utils.observer import *

class FixedQuantize(QuantizeBase):

    def __init__(self, observer,mode=0):
        super(FixedQuantize, self).__init__(observer)
        self.register_buffer('scale', torch.tensor([1.0], dtype=torch.float))
        self.register_buffer('zero_point', torch.tensor([0], dtype=torch.int))
        self.mode = mode


    def forward(self, X, mode=0):
        if self.statistics_enabled[0] == 1:
            # .detach(): requires_grad = False
            self.observer(X.detach())

        if self.getscale_enabled[0] == 1:
            # _scale, _zero_point = self.calculate_qparams()
            _scale, _zero_point = self.calculate_qparams(self.mode)
            _scale, _zero_point = _scale.to(self.scale.device), _zero_point.to(self.zero_point.device)
            # per_channel & per_layer
            if self.is_per_channel:
                self.scale.resize_(_scale.shape)
                self.zero_point.resize_(_zero_point.shape)
            self.scale.copy_(_scale)
            self.zero_point.copy_(_zero_point)

        if self.quant_enabled[0] == 1:
            if self.is_per_channel:
                X = _quantize_per_channel(
                    X, self.scale, self.zero_point, self.ch_axis,
                    self.quant_min, self.quant_max)
                # print(f'Input Run Correct!')
                # print(f'Weight Run Correct!')
            else:
                X = _quantize_per_tensor(
                    X, self.scale, self.zero_point,
                    self.quant_min, self.quant_max)
                # print(f'Input Run Correct!')
                # print(f'现在在对全连接层做量化!')
        return X

    def extra_repr(self):
        return 'quant_min={}, quant_max={}, per_channel={}, symmetry={} ' \
               'scale={}, zero_point={}, mode={}'.format(
                   self.quant_min, self.quant_max,
                   self.is_per_channel, self.is_symmetry, self.scale if self.ch_axis == -1 else 'List',
                   self.zero_point if self.ch_axis == -1 else 'List',
                   self.mode)

    def _load_from_state_dict(self, state_dict, prefix, local_metadata, strict,
                              missing_keys, unexpected_keys, error_msgs):
        # Removing this function throws an error that the the size of the loaded tensor does not match the original size
        # i.e., These buffers start out with numel 0 and become numel 1 once they have their first forward pass.
        local_state = ['scale', 'zero_point']
        for name in local_state:
            key = prefix + name
            if key in state_dict:
                val = state_dict[key]
                # Custom handling to allow loading scale and zero_point
                # of size N into uninitialized buffers of size 0. The
                # buffers are resized here, and the values are copied in
                # the default state_dict loading code of the parent.
                if name == 'scale':
                    self.scale.resize_(val.shape)
                else:
                    assert name == 'zero_point'
                    self.zero_point.resize_(val.shape)
                # For torchscript module we need to update the attributes here since we do not
                # call the `_load_from_state_dict` function defined module.py
                if torch.jit.is_scripting():
                    if name == 'scale':
                        self.scale.copy_(val)
                    else:
                        assert name == 'zero_point'
                        self.zero_point.copy_(val)
            elif strict:
                missing_keys.append(key)
        super(FixedQuantize, self)._load_from_state_dict(state_dict, prefix, local_metadata, strict, missing_keys, unexpected_keys, error_msgs)