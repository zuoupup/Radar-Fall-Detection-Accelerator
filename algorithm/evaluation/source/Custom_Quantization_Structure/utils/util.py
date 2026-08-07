from torch.autograd import Function
import torch
import collections.abc as container_abcs
import numpy as np
from itertools import repeat
import math

class Round(Function):
    @staticmethod
    def forward(self, input):
        output = torch.round(input)
        return output
    @staticmethod
    def backward(self, grad_output):
        grad_input = grad_output.clone()
        return grad_input

class Floor(Function):
    @staticmethod
    def forward(self, input):
        output = torch.floor(input)
        return output
    @staticmethod
    def backward(self, grad_output):
        grad_input = grad_output.clone()
        return grad_input

class RoundSTE(Function):
    @staticmethod
    def forward(ctx, x):
        return torch.round(x)

    @staticmethod
    def backward(ctx, grad_output):
        return grad_output  # 让梯度直接传递

# 使用 RoundSTE 进行量化
def round_ste(x):
    return RoundSTE.apply(x)


def floor_ste(x: torch.Tensor):
    """
    Implement Straight-Through Estimator for rounding operation.
    """
    return (x.floor() - x).detach() + x

class RoundNoZeroSTE(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x):
        x_int = torch.round(x)
        mask = (x_int == 0)
        sign = torch.sign(x)
        sign[sign == 0] = 1
        x_int = torch.where(mask, sign, x_int)

        return x_int

    @staticmethod
    def backward(ctx, grad_output):
        return grad_output


def round_ste_nozero(x):
    return RoundNoZeroSTE.apply(x)


def _quantize_per_tensor(x, scale, zero_point, quant_min, quant_max):
    x_int = round_ste(x / scale) + zero_point
    x_quant = torch.clamp(x_int, quant_min, quant_max)
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant

def _quantize_per_channel(x, scale, zero_point, ch_axis, quant_min, quant_max):
    new_shape = [1] * len(x.shape)
    new_shape[ch_axis] = x.shape[ch_axis]
    scale = scale.reshape(new_shape)
    zero_point = zero_point.reshape(new_shape)
    x_int = round_ste(x / scale) + zero_point
    x_quant = torch.clamp(x_int, quant_min, quant_max)
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant

def _quantize_per_tensor_nozero(x, scale, zero_point, quant_min, quant_max):
    # 1) 先标准化并四舍五入
    x_scaled = x / scale
    x_int    = round_ste(x_scaled)               # 例如 [-0.3, +0.2] → 0
    # 2) 把本来量到 0 的小幅度正数/负数推向 ±1
    #    注意：这里用 x_scaled 判断符号，比直接看 x_int 更准确
    pos_mask = (x_int == 0) & (x_scaled >  0)
    neg_mask = (x_int == 0) & (x_scaled <  0)
    x_int = torch.where(pos_mask, torch.ones_like(x_int),  x_int)
    x_int = torch.where(neg_mask, -torch.ones_like(x_int), x_int)
    # 3) 加上 zero_point，做范围截断
    x_quant = x_int + zero_point
    x_quant = torch.clamp(x_quant, quant_min, quant_max+1)
    # 4) 去量化
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant


def _quantize_per_channel_nozero(x, scale, zero_point, ch_axis, quant_min, quant_max):
    new_shape = [1] * len(x.shape)
    new_shape[ch_axis] = x.shape[ch_axis]
    scale = scale.reshape(new_shape)
    zero_point = zero_point.reshape(new_shape)
    # 1) 先标准化并四舍五入
    x_scaled = x / scale
    x_int    = round_ste(x_scaled)               # 例如 [-0.3, +0.2] → 0
    pos_mask = (x_int == 0) & (x_scaled >  0)
    neg_mask = (x_int == 0) & (x_scaled <  0)
    x_int = torch.where(pos_mask, torch.ones_like(x_int),  x_int)
    x_int = torch.where(neg_mask, -torch.ones_like(x_int), x_int)
    x_quant = x_int + zero_point
    x_quant = torch.clamp(x_quant, quant_min, quant_max+1)
    # 4) 去量化
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant

def _dequantize_per_tensor(x_quant, scale, zero_point):
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant

def _dequantize_per_channel(x_quant, scale, zero_point, ch_axis):
    new_shape = [1] * len(x_quant.shape)
    new_shape[ch_axis] = x_quant.shape[ch_axis]
    scale = scale.reshape(new_shape)
    zero_point = zero_point.reshape(new_shape)
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant



def quantize_per_channel(x, scale, zero_point, ch_axis, quant_min, quant_max):
    new_shape = [1] * len(x.shape)
    new_shape[ch_axis] = x.shape[ch_axis]
    scale = scale.reshape(new_shape)
    zero_point = zero_point.reshape(new_shape)
    x_int = round_ste(x / scale) + zero_point
    x_quant = torch.clamp(x_int, quant_min, quant_max)

    return x_quant

def dequantize_per_channel(x_quant, scale, zero_point, ch_axis):
    new_shape = [1] * len(x_quant.shape)
    new_shape[ch_axis] = x_quant.shape[ch_axis]
    scale = scale.reshape(new_shape)
    zero_point = zero_point.reshape(new_shape)
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant


def quantize_per_tensor(x, scale, zero_point, quant_min, quant_max):
    # x_int = Round.apply(x / scale) + zero_point
    x_int = round_ste(x / scale) + zero_point
    x_quant = torch.clamp(x_int, quant_min, quant_max)
    # print(f'量化后的激活值是： {x_quant}')
    return x_quant



# def allshift_per_channel(x, scale, zero_point, ch_axis, q_min, q_max):
#     new_shape = [1] * len(x.shape)
#     new_shape[ch_axis] = x.shape[ch_axis]
#     scale = scale.reshape(new_shape)
#     zero_point = zero_point.reshape(new_shape)
#     x_int = round_ste(x / scale) + zero_point  # STE 版的 round 量化
#     sign = torch.sign(x_int)
#     num = torch.log2(torch.abs(x_int))
#     num = torch.round(num)
#     out = sign * (2 ** num)
#     out = torch.clamp(out, q_min, q_max + 1)
#     # print(f'Per-Channel POT量化后的值是：{out}')
#     x_dequant = (out - zero_point) * scale
#     return x_dequant


def allshift_per_channel(x, scale, zero_point, ch_axis, q_min, q_max):
    # 1) reshape scale & zp 以广播到 x
    shape = [1] * x.ndim
    shape[ch_axis] = x.shape[ch_axis]
    s = scale.view(shape)
    z = zero_point.view(shape)
    # 2) linear fake‑quant → int
    x_scaled = x / s
    x_int    = round_ste(x_scaled).clamp(q_min, q_max+1) + z
    # 3) POT 映射
    sign = x_int.sign()
    mag  = x_int.abs()
    # 对 0 保持 0；对非 0 按 log2 最近幂映射
    # mag_nz = mag.clone().clamp(min=1)  # 避免 log2(0)
    mag_nz = torch.where(mag>0, mag, torch.ones_like(mag))
    exp = torch.round(torch.log2(mag_nz))
    # 限制指数范围为 [0, log2(q_max)]
    max_k = int(math.log2(q_max+1))
    exp = exp.clamp(0, max_k)
    q_int = torch.where(
        mag>0,
        sign * (2.0 ** exp),
        torch.zeros_like(mag)
    ).clamp(q_min, q_max+1)
    # print(f'pot量化后的值是：{q_int}')
    # 4) dequantize
    x_dequant = (q_int - z) * s
    return x_dequant



def allshift_per_tensor(x, scale, zero_point, q_min, q_max):
    s = scale
    z = zero_point
    x_scaled = x / s
    x_int    = round_ste(x_scaled).clamp(q_min, q_max+1) + z
    sign = x_int.sign()
    mag  = x_int.abs()
    mag_nz = torch.where(mag>0, mag, torch.ones_like(mag))
    exp = torch.round(torch.log2(mag_nz))
    # 限制指数范围为 [0, log2(q_max)]
    max_k = int(math.log2(q_max+1))
    exp = exp.clamp(0, max_k)
    q_int = torch.where(
        mag>0,
        sign * (2.0 ** exp),
        torch.zeros_like(mag)
    ).clamp(q_min, q_max+1)
    # print(f'pot量化后的值是：{q_int}')
    # 4) dequantize
    x_dequant = (q_int - z) * s
    return x_dequant



# def allshift_per_tensor(x, scale, zero_point, q_min, q_max):
#     x_int = round_ste(x / scale) + zero_point  # STE 版的 round 量化
#     sign = torch.sign(x_int)
#     num = torch.log2(torch.abs(x_int))
#     num = torch.round(num)
#     out = sign * (2 ** num)
#     out = torch.clamp(out, q_min, q_max + 1)
#     # print(f'Per-Tensor POT量化后的值是：{out}')
#     x_dequant = (out - zero_point) * scale
#     return x_dequant


def oneadder_sparse_5to4bit_per_channel(x, scale, zero_point, ch_axis, q_min, q_max):
    # 量化输入
    x_quant = quantize_per_channel(x, scale, zero_point, ch_axis, q_min, q_max)
    # 处理符号
    sign = torch.sign(x_quant)
    sign = torch.where(sign == 0, torch.tensor(1, dtype=sign.dtype, device=sign.device), sign)
    q_abs = torch.abs(x_quant)
    # 计算第一部分
    q1 = torch.where(q_abs > 0, torch.round(torch.log2(q_abs)), torch.tensor(0, dtype=q_abs.dtype, device=q_abs.device))
    n1 = 2 ** q1
    # 计算剩余部分
    r2 = q_abs - n1
    s2 = torch.sign(r2)
    q2 = torch.where(r2 > 0, torch.round(torch.log2(torch.abs(r2))), torch.tensor(0, dtype=r2.dtype, device=r2.device))
    n2 = s2 * (2 ** q2)
    # 合并结果
    q_num = n1 + n2

    q_num = torch.where(q_num == 14, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 13, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 12, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 11, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 10, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 9, torch.as_tensor(7, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 8, torch.as_tensor(7, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 6, torch.as_tensor(7, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = q_num * sign
    q_num = torch.where(q_num == 16, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.clamp(q_num, q_min, q_max)

    # print(f'Per-Channel OPOT量化后的值是：{q_num}')

    x_dequant = dequantize_per_channel(q_num, scale, zero_point, ch_axis)
    # x_dequant = (q_num - zero_point) * scale
    return x_dequant

def oneadder_sparse_5to4bit_per_tensor(x, scale, zero_point, q_min, q_max):

    x_quant = quantize_per_tensor(x, scale, zero_point, q_min, q_max)
    sign = torch.sign(x_quant)
    sign = torch.where(sign == 0, torch.tensor(1, dtype=sign.dtype, device=sign.device), sign)
    q_abs = torch.abs(x_quant)

    q1 = torch.where(q_abs > 0, torch.round(torch.log2(q_abs)), torch.tensor(0, dtype=q_abs.dtype, device=q_abs.device))
    n1 = 2 ** q1
    r2 = q_abs - n1
    s2 = torch.sign(r2)
    q2 = torch.where(r2 > 0, torch.round(torch.log2(torch.abs(r2))), torch.tensor(0, dtype=r2.dtype, device=r2.device))
    n2 = s2 * (2 ** q2)
    q_num = n1 + n2

    q_num = torch.where(q_num == 14, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 13, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 12, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 11, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 10, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 9, torch.as_tensor(7, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 8, torch.as_tensor(7, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.where(q_num == 6, torch.as_tensor(7, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = q_num * sign
    q_num = torch.where(q_num == 16, torch.as_tensor(15, dtype=q_num.dtype).to('cuda'), q_num)
    q_num = torch.clamp(q_num, q_min, q_max)

    # print(f'Per-Tensor OPOT量化后的值是：{q_num}')

    x_dequant = (q_num - zero_point) * scale
    return x_dequant

def APOT(x, scale, zero_point, ch_axis, q_min, q_max):

    # x_quant = quantize_per_channel(x, scale, zero_point, ch_axis, q_min, q_max)
    new_shape = [1] * len(x.shape)
    new_shape[ch_axis] = x.shape[ch_axis]
    scale = scale.reshape(new_shape)
    zero_point = zero_point.reshape(new_shape)
    x_int = round_ste(x / scale) + zero_point
    x_quant = torch.clamp(x_int, q_min, q_max)

    sign = torch.sign(x_quant)
    sign = torch.where(sign == 0, torch.as_tensor(1, dtype=sign.dtype).to('cuda'), sign)
    q = torch.round(torch.abs(x_quant / scale))

    q1 = torch.round(torch.log2(torch.abs(q)))

    n1 = 2 ** q1
    r2 = q - n1
    s2 = torch.sign(r2)
    q2 = torch.round(torch.log2(torch.abs(r2)))

    n2 = s2 * 2 ** q2
    q_num = n1 + n2

    # q_num = torch.where(q_num == 15, torch.as_tensor(16, dtype=q_num.dtype).to('cuda'), q_num)
    # q_num = torch.where(q_num == 14, torch.as_tensor(16, dtype=q_num.dtype).to('cuda'), q_num)
    # q_num = torch.where(q_num == 9, torch.as_tensor(8, dtype=q_num.dtype).to('cuda'), q_num)
    # q_num = torch.where(q_num == 7, torch.as_tensor(6, dtype=q_num.dtype).to('cuda'), q_num)
    # q_num = torch.where(q_num == 5, torch.as_tensor(4, dtype=q_num.dtype).to('cuda'), q_num)
    # q_num = torch.where(q_num == 3, torch.as_tensor(2, dtype=q_num.dtype).to('cuda'), q_num)
    # q_num = torch.where(q_num == 1, torch.as_tensor(0, dtype=q_num.dtype).to('cuda'), q_num)

    q_num = q_num * sign

    q_num = torch.clamp(q_num, q_min, q_max)

    # x_dequant = (q_num - zero_point) * scale
    x_dequant = dequantize_per_channel(q_num, scale, zero_point, ch_axis)
    return x_dequant


class FunLSQ(torch.autograd.Function):
    @staticmethod
    def forward(ctx, weight, alpha, g, Qn, Qp):
        assert alpha > 0, 'alpha = {}'.format(alpha)
        ctx.save_for_backward(weight, alpha)
        ctx.other = g, Qn, Qp
        q_w = (weight / alpha).round().clamp(Qn, Qp)
        # q_w = RoundClamp.apply(weight / alpha, Qn, Qp)
        w_q = q_w * alpha
        return w_q

    @staticmethod
    def backward(ctx, grad_weight):
        weight, alpha = ctx.saved_tensors
        g, Qn, Qp = ctx.other
        q_w = weight / alpha
        indicate_small = (q_w < Qn).float()
        indicate_big = (q_w > Qp).float()
        # indicate_middle = torch.ones(indicate_small.shape).to(indicate_small.device) - indicate_small - indicate_big
        indicate_middle = 1.0 - indicate_small - indicate_big # Thanks to @haolibai
        grad_alpha = ((indicate_small * Qn + indicate_big * Qp + indicate_middle * (
                -q_w + q_w.round())) * grad_weight * g).sum().unsqueeze(dim=0)
        grad_weight = indicate_middle * grad_weight
        return grad_weight, grad_alpha, None, None, None