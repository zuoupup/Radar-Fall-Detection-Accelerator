import torch.nn as nn
import copy

import torch
import torch.fx as fx
from typing import Tuple, Dict, Any, Iterable, Type


def fuse_conv_bn_eval(conv, bn, transpose=False):
    assert(not (conv.training or bn.training)), "Fusion only for eval!"
    fused_conv = copy.deepcopy(conv)

    fused_conv.weight, fused_conv.bias = \
        fuse_conv_bn_weights(fused_conv.weight, fused_conv.bias,
                             bn.running_mean, bn.running_var, bn.eps, bn.weight, bn.bias, transpose)
    return fused_conv

def fuse_conv_bn_weights(conv_w, conv_b, bn_rm, bn_rv, bn_eps, bn_w, bn_b, transpose=False):
    if conv_b is None:
        conv_b = torch.zeros_like(bn_rm)
    if bn_w is None:
        bn_w = torch.ones_like(bn_rm)
    if bn_b is None:
        bn_b = torch.zeros_like(bn_rm)
    bn_var_rsqrt = torch.rsqrt(bn_rv + bn_eps)

    if transpose:
        shape = [1, -1] + [1] * (len(conv_w.shape) - 2)
    else:
        shape = [-1, 1] + [1] * (len(conv_w.shape) - 2)

    conv_w = conv_w * (bn_w * bn_var_rsqrt).reshape(shape)
    conv_b = (conv_b - bn_rm) * bn_var_rsqrt * bn_w + bn_b

    return torch.nn.Parameter(conv_w), torch.nn.Parameter(conv_b)

def matches_module_pattern(pattern: Iterable[Type], node: fx.Node, modules: Dict[str, Any]):
    if len(node.args) == 0:
        return False
    # 前置节点-> 当前节点 子图  依次和 模板进行匹配
    nodes: Tuple[Any, fx.Node] = (node.args[0], node)
    for expected_type, current_node in zip(pattern, nodes):
        if not isinstance(current_node, fx.Node):
            return False
        if current_node.op != 'call_module':
            return False
        if not isinstance(current_node.target, str):
            return False
        if current_node.target not in modules:
            return False
        # 节点类型和 模板节点类型一致
        if type(modules[current_node.target]) is not expected_type:
            return False
    return True

def _parent_name(target : str) -> Tuple[str, str]:
    """
    Splits a qualname into parent path and last atom.
    For example, `foo.bar.baz` -> (`foo.bar`, `baz`)
    """
    *parent, name = target.rsplit('.', 1)
    return parent[0] if parent else '', name

def replace_node_module(node: fx.Node, modules: Dict[str, Any], new_module: torch.nn.Module):
    assert(isinstance(node.target, str))
    parent_name, name = _parent_name(node.target)
    modules[node.target] = new_module
    setattr(modules[parent_name], name, new_module)

def fuse(model: torch.nn.Module, inplace=False) -> torch.nn.Module:
    """
    Fuses convolution/BN layers for inference purposes. Will deepcopy your
    model by default, but can modify the model inplace as well.
    """
    # 匹配模板
    patterns = [(nn.Conv1d, nn.BatchNorm1d),
                (nn.Conv2d, nn.BatchNorm2d),
                (nn.Conv3d, nn.BatchNorm3d)]
    if not inplace:
        model = copy.deepcopy(model)
    # 获取fx计算图
    fx_model = fx.symbolic_trace(model)
    # 获取计算图对应的模块
    modules = dict(fx_model.named_modules())
    # 优化融合后的计算图
    new_graph = copy.deepcopy(fx_model.graph)

    for pattern in patterns:# 迭代匹配模版
        for node in new_graph.nodes:# 迭代计算图节点
            # 模板匹配
            if matches_module_pattern(pattern, node, modules):
                # 当前节点为bn，前置节点当前节点的参数node.args[0] 为conv
                # conv 仅能被 bn使用，否则不能融合
                if len(node.args[0].users) > 1:  # Output of conv is used by other nodes
                    continue
                # 从模块中获取对应的节点实体对象
                conv = modules[node.args[0].target]
                bn = modules[node.target]
                print(node.args[0])
                print(node.args[0].target)
                if not bn.track_running_stats:
                    continue
                # 融合conv+bn成一个新的conv实体
                fused_conv = fuse_conv_bn_eval(conv, bn)
                # 更新模块内的实体
                replace_node_module(node.args[0], modules, fused_conv)
                # 将使用bn的链接，全部更新为链接到前置conv节点
                node.replace_all_uses_with(node.args[0])
                # 删除 bn节点
                new_graph.erase_node(node)
    # 生成新的 fx模块对象
    return fx.GraphModule(fx_model, new_graph)