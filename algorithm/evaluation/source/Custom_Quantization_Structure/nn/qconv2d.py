import torch
import torch.nn
from torch.nn import functional as F
import math
from .util import (
    floatToint_per_channel,
    floatToint_per_tensor,
    intTofloat_per_channel,
    intTofloat_per_tensor,
)

class QConv2d(torch.nn.Conv2d):
    def __init__(
        self, in_channels, out_channels, kernel_size, stride = 1, padding = 0, padding_mode = 'zeros',
        dilation = 1, groups = 1, bias=True, layer_config = None):

        super().__init__(in_channels, out_channels, kernel_size, stride, padding, dilation, groups, bias, padding_mode)

        self.qconfig = layer_config
        self.input_quant = layer_config.input_quant()
        self.weight_quant = layer_config.weight_quant()
        self.bias_quant = layer_config.bias_quant()
        # self.output_quant = layer_config.output_quant()

    def forward(self, input):
        if self.padding_mode != 'zeros':
            input = F.pad(input, self._reversed_padding_repeated_twice, mode = self.padding_mode)
        else:
            input = F.pad(input, self._reversed_padding_repeated_twice, mode = "constant", value = 0)
        input = self.input_quant(input)
        weight = self.weight_quant(self.weight)
        self.bias_quant.scale = self.input_quant.scale * self.weight_quant.scale
        bias = self.bias_quant(self.bias)
        output = F.conv2d(input, weight, bias, self.stride, (0,0), self.dilation, self.groups)
        # output = self.output_quant(output)

        return output

    @classmethod
    def from_float(cls, mod):
        layer_config = mod.qconfig
        qconv = cls(in_channels=mod.in_channels, out_channels=mod.out_channels, kernel_size=mod.kernel_size,
                            stride=mod.stride, padding=mod.padding, dilation=mod.dilation, groups=mod.groups,
                            bias=mod.bias is not None, padding_mode=mod.padding_mode,
                            layer_config=layer_config)
        qconv.weight = mod.weight
        if mod.bias is not None:
            qconv.bias = mod.bias
        return qconv
