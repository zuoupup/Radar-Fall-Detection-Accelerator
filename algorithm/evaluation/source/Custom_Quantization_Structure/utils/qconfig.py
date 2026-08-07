import torch, torch.nn as nn
from collections import namedtuple
from ..utils.observer import (
    MinMaxObserver, EMAMinMaxObserver, LSQObserver, PercentileObserver)


ObserverDict = {
    'MinMaxobserver':     MinMaxObserver,
    'EMAMinMaxObserver':  EMAMinMaxObserver,
    'LSQObserver':        LSQObserver,
    'PercentileObserver': PercentileObserver,
}

class QConfig(namedtuple('QConfig',
        ['input_quant', 'weight_quant', 'bias_quant', 'output_quant'])):
    __slots__ = ()

# ── ↓ 函数体内部再 import quant ↓ ────────────────────────────────────────
def QuantConfig(cfg, is_depthwise=False):
    from Custom_Quantization_Structure.quant import (
        FixedQuantize, BiasfixedQuantize, LSQFixedQuantize,
        Oneadder_Quantize, AllshiftFakeQuantize,FixedNozeroFakeQuantize)
    from Custom_Quantization_Structure import Scale
    QDict = {
        'FixedQuantize': FixedQuantize,
        'BiasfixedQuantize': BiasfixedQuantize,
        'LSQFixedQuantize': LSQFixedQuantize,
        'Oneadder_Quantize': Oneadder_Quantize,
        'AllshiftFakeQuantize': AllshiftFakeQuantize,
        'FixedNozeroFakeQuantize': FixedNozeroFakeQuantize
    }

    in_sym = cfg.symmetry; w_sym = b_sym = True; out_sym = cfg.symmetry
    in_bit, w_bit, out_bit = cfg.x_quant_bits, cfg.w_quant_bits, cfg.y_quant_bits
    in_pc=False; w_pc=b_pc=is_depthwise; out_pc=False; pot=cfg.power_of_2

    act_q = 'FixedQuantize'
    weight_q = ('FixedQuantize' if cfg.weight==Scale.Fixed else
                'Oneadder_Quantize' if cfg.weight==Scale.OPOT else
                'AllshiftFakeQuantize' if cfg.weight==Scale.POT else
                'FixedNozeroFakeQuantize')

    x_obs, w_obs = 'MinMaxobserver', 'MinMaxobserver'

    input_q = QDict[act_q].with_args(
        observer = ObserverDict[x_obs](
            quant_min = -2**(in_bit-1) if in_sym else 0,
            quant_max =  2**(in_bit-1)-1 if in_sym else 2**in_bit-1,
            per_channel=in_pc, symmetry=in_sym, pot_scale=pot)
    )

    # if weight_q == 'DenseShiftQuantize':
    #     weight_quant = DenseShiftQuantize
    # else:
    #     weight_quant = QDict[weight_q].with_args(
    #         observer = ObserverDict[w_obs](
    #             quant_min=-2**(w_bit-1), quant_max=2**(w_bit-1)-1,
    #             per_channel=w_pc, symmetry=w_sym, pot_scale=pot,
    #             ch_axis=0 if w_pc else -1)
    #     )


    weight_quant = QDict[weight_q].with_args(
        observer = ObserverDict[w_obs](
            quant_min=-2**(w_bit-1), quant_max=2**(w_bit-1)-1,
            per_channel=w_pc, symmetry=w_sym, pot_scale=pot,
            ch_axis=0 if w_pc else -1)
    )

    bias_q = BiasfixedQuantize.with_args(
        observer = MinMaxObserver(quant_min=-2**11, quant_max=2**11-1,
            per_channel=b_pc, symmetry=b_sym, pot_scale=pot,
            ch_axis=0 if b_pc else -1)
    )

    output_q = QDict[act_q].with_args(
        observer = ObserverDict[x_obs](
            quant_min=-2**(out_bit-1) if out_sym else 0,
            quant_max= 2**(out_bit-1)-1 if out_sym else 2**out_bit-1,
            per_channel=out_pc, symmetry=out_sym, pot_scale=pot,
            ch_axis=1 if out_pc else -1)
    )

    return QConfig(input_q, weight_quant, bias_q, output_q)
