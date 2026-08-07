import torch
from torch.nn import functional as F
from .quantize_base import QuantizeBase
from Custom_Quantization_Structure.utils.util import (
    Round,
)

class BiasfixedQuantize(QuantizeBase):

    def __init__(self, observer):
        super(BiasfixedQuantize, self).__init__(observer)
        self.register_buffer('scale', torch.tensor([1.0], dtype=torch.float))

    def forward(self, X):

        if self.quant_enabled[0] == 1:
            if self.is_per_channel:
                new_shape = [1] * len(X.shape)
                new_shape[self.ch_axis] = X.shape[self.ch_axis]
                scale = self.scale.reshape(new_shape)
                X = X / scale
                X = Round.apply(X)
                X = X * scale
            else:
                X = X / self.scale
                X = Round.apply(X)
                X = X * self.scale

        return X


    def extra_repr(self):
        return 'quant_min={}, quant_max={} ' \
                'per_channel={}, symmetry={}, scale={}'.format(
                   self.quant_min, self.quant_max,
                   self.is_per_channel, self.is_symmetry, self.scale if self.ch_axis == -1 else 'List',
                   )

    def _save_to_state_dict(self, destination, prefix, keep_vars):
        # We cannot currently register scalar values as buffers, so need to manually
        # specify serialization here.
        super(BiasfixedQuantize, self)._save_to_state_dict(destination, prefix, keep_vars)
        destination[prefix + 'scale'] = self.scale


    def _load_from_state_dict(self, state_dict, prefix, local_metadata, strict,
                              missing_keys, unexpected_keys, error_msgs):
        # Removing this function throws an error that the the size of the loaded tensor does not match the original size
        # i.e., These buffers start out with numel 0 and become numel 1 once they have their first forward pass.
        local_state = ['scale']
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
                # For torchscript module we need to update the attributes here since we do not
                # call the `_load_from_state_dict` function defined module.py
                if torch.jit.is_scripting():
                    if name == 'scale':
                        self.scale.copy_(val)
            elif strict:
                missing_keys.append(key)
        super(BiasfixedQuantize, self)._load_from_state_dict(state_dict, prefix, local_metadata, strict, missing_keys, unexpected_keys, error_msgs)