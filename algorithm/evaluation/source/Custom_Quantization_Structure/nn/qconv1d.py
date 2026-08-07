import torch
import torch.nn.functional as F


class QConv1d(torch.nn.Conv1d):
    def __init__(
        self, in_channels, out_channels, kernel_size, stride=1, padding=0, padding_mode='zeros', dilation=1, groups=1, bias=True, layer_config=None):
        mode = 1 if (groups == in_channels and in_channels!=1) or  (in_channels // groups == 4) else 0
        # if mode == 1 and in_channels != out_channels:
        #     print(f"[WARNING] Depthwise Conv: in_channels({in_channels}) ≠ out_channels({out_channels})，降级为普通卷积")
        #     mode = 0  # 降级为普通卷积
        # if mode == 1:
        #     print(f"已经在执行逐深度卷积！")
        # else:
        #     print(f"正在执行标准卷积！")
        super().__init__(in_channels, out_channels, kernel_size, stride, padding, dilation, groups, bias, padding_mode)
        self.qconfig = layer_config
        self.mode = mode
        self.input_quant = layer_config.input_quant()
        self.weight_quant = layer_config.weight_quant(mode=self.mode)
        self.bias_quant = layer_config.bias_quant()

    def forward(self, input):
        input = self.input_quant(input)
        # print(f'激活值是： {input}')
        weight = self.weight_quant(self.weight)
        # print(f'权重值是： {weight}')
        # -------------------------量化版本-------------------------
        if self.bias is not None:
            self.bias_quant.scale = self.input_quant.scale * self.weight_quant.scale
            bias = self.bias_quant(self.bias)
        else:
            bias = None

        # bias = self.bias
        output = F.conv1d(input, weight, bias, stride=self.stride, padding=self.padding,dilation=self.dilation, groups=self.groups)

        return output

    @classmethod
    def from_float(cls, mod):
        """浮点卷积转换为量化卷积"""
        layer_config = mod.qconfig
        # 这里确保 mode 计算正确
        mode = 1 if mod.groups == mod.in_channels and mod.groups > 1 else 0
        # print(f"Converting Conv1d: in_channels={mod.in_channels}, out_channels={mod.out_channels}, groups={mod.groups}, mode={mode}")
        qconv = cls(
            in_channels=mod.in_channels,
            out_channels=mod.out_channels,
            kernel_size=mod.kernel_size,
            stride=mod.stride,
            padding=mod.padding,
            dilation=mod.dilation,
            groups=mod.groups,
            bias=mod.bias is not None,
            padding_mode=mod.padding_mode,
            layer_config=layer_config
        )
        qconv.weight = mod.weight
        if mod.bias is not None:
            qconv.bias = mod.bias
        return qconv


# --------------------------------------------------------上面是原始版本---------------------------------------------------------

# import torch
# import torch.nn as nn
# import torch.nn.functional as F
# from Custom_Quantization_Structure.quant.dense_shift import DenseShiftQuantize
# import math

# class QConv1d(nn.Conv1d):
#     """
#     Conv1d + DenseShift量化
#     """
#     def __init__(self,
#                  in_channels, out_channels, kernel_size,
#                  stride=1, padding=0, dilation=1, groups=1,
#                  bias=True, padding_mode='zeros',
#                  layer_config=None):
#         super().__init__(in_channels, out_channels, kernel_size,
#                          stride, padding, dilation, groups, bias, padding_mode)

#         if layer_config is None:
#             raise ValueError("QConv1d needs layer_config")

#         # ---------- 量化模块 ----------
#         self.act_quant = layer_config.input_quant()
#         # DenseShift量化参数
#         self.weight_quant = DenseShiftQuantize(T_val=getattr(layer_config, "w_quant_bits", 8))
#         self.add_module("weight_quant", self.weight_quant)
#         self.bias_quant = None          # 暂用浮点bias

#     def forward(self, x):
#         x_q = self.act_quant(x)
#         w_q = self.weight_quant(self.weight)
#         y = F.conv1d(x_q, w_q, bias=None,
#                      stride=self.stride, padding=self.padding,
#                      dilation=self.dilation, groups=self.groups)
#         if self.bias is not None:      # fp32 bias
#             y = y + self.bias.view(1, -1, 1)
#         return y

#     @classmethod
#     def from_float(cls, float_conv: nn.Conv1d):
#         """
#         Convert nn.Conv1d → QConv1d.
#         """
#         q = cls(in_channels   = float_conv.in_channels,
#                 out_channels  = float_conv.out_channels,
#                 kernel_size   = float_conv.kernel_size,
#                 stride        = float_conv.stride,
#                 padding       = float_conv.padding,
#                 dilation      = float_conv.dilation,
#                 groups        = float_conv.groups,
#                 bias          = float_conv.bias is not None,
#                 padding_mode  = float_conv.padding_mode,
#                 layer_config  = float_conv.qconfig)

#         q.weight.data.copy_(float_conv.weight.data)
#         if float_conv.bias is not None:
#             q.bias.data.copy_(float_conv.bias.data)
#         return q
