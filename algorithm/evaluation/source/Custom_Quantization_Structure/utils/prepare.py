import torch
import torch.nn as nn
import copy
import torch.fx as fx
from typing import Tuple, Dict, Any, Iterable, Type

import Custom_Quantization_Structure.quant
from .qconfig import QuantConfig

# ------- 工具 -------
def _parent_name(target: str) -> Tuple[str, str]:
    *parent, name = target.rsplit('.', 1)
    return parent[0] if parent else '', name

def replace_node_module(node: fx.Node, modules: Dict[str, Any], new_module: nn.Module):
    parent_name, name = _parent_name(node.target)
    modules[node.target] = new_module
    setattr(modules[parent_name], name, new_module)

# ------- 主函数 -------
def prepare_for_qconfig(
    model: nn.Module,
    layer_cfg_or_callable: "GlobalConfig | Callable[[nn.Module], Any]",
    inplace: bool = False
) -> fx.GraphModule:

    # 延迟导入 Custom_Quantization_Structure
    import Custom_Quantization_Structure

    DEFAULT_NN_MODULE_MAPPINGS = {
        nn.Conv1d: Custom_Quantization_Structure.QConv1d,
        nn.Conv2d: Custom_Quantization_Structure.QConv2d,
        nn.Linear: Custom_Quantization_Structure.QLinear
    }

    if not inplace:
        model = copy.deepcopy(model)

    gm = fx.symbolic_trace(model)
    modules = dict(gm.named_modules())
    new_graph = copy.deepcopy(gm.graph)

    mapping = DEFAULT_NN_MODULE_MAPPINGS

    for node in new_graph.nodes:
        if node.op != "call_module":
            continue

        float_mod = modules[node.target]
        mod_type  = type(float_mod)
        if mod_type not in mapping:
            continue

        # ---- 1. 逐层拿 layer_config ----
        # layer_cfg = layer_cfg_or_callable(float_mod) if callable(layer_cfg_or_callable) \
        #             else copy.deepcopy(layer_cfg_or_callable)
        # utils/prepare.py 中第 55 行左右
        name = node.name
        layer_cfg = layer_cfg_or_callable(name, float_mod) if callable(layer_cfg_or_callable) else copy.deepcopy(layer_cfg_or_callable)


        # ---- 2. 决定 per‑channel ----
        is_dw = isinstance(float_mod, nn.Conv1d) and \
                float_mod.groups == float_mod.in_channels and float_mod.groups > 1
        pc_override = getattr(layer_cfg, "per_channel", None)
        qcfg = QuantConfig(layer_cfg, is_depthwise = is_dw if pc_override is None else pc_override)

        # ---- 3. 把 qconfig 先挂到浮点层 ----
        float_mod.qconfig = qcfg

        # ---- 4. 替换成量化层 ----
        q_mod = mapping[mod_type].from_float(float_mod)   # 这里内部会再用 mod.qconfig
        replace_node_module(node, modules, q_mod)

    return fx.GraphModule(gm, new_graph)