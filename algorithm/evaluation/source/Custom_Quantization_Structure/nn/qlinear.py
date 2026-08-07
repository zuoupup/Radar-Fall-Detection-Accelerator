import torch
import torch.nn
from torch.nn import functional as F
from .util import (
    floatToint_per_channel,
    floatToint_per_tensor,
    intTofloat_per_channel,
    intTofloat_per_tensor,
)

class QLinear(torch.nn.Linear):
    def __init__(
        self, in_features, out_features, bias = True, layer_config = None):

        super().__init__(in_features, out_features, bias)

        self.qconfig = layer_config
        self.input_quant = layer_config.input_quant()
        self.weight_quant = layer_config.weight_quant()
        self.bias_quant = layer_config.bias_quant()
        self.output_quant = layer_config.output_quant()

    def forward(self, input):
        input = self.input_quant(input)
        weight = self.weight_quant(self.weight)
        self.bias_quant.scale = self.input_quant.scale * self.weight_quant.scale
        bias = self.bias_quant(self.bias)
        if self.bias == None:
            bias = None
        else:
            bias = self.bias_quant(self.bias)
        output = F.linear(input, weight, bias)
        output = self.output_quant(output)

        return output

    @classmethod
    def from_float(cls, mod):
        layer_config = mod.qconfig
        qlinear = cls(in_features=mod.in_features, out_features=mod.out_features, bias=mod.bias is not None, layer_config=layer_config)
        qlinear.weight = mod.weight
        if mod.bias is not None:
            qlinear.bias = mod.bias
        return qlinear