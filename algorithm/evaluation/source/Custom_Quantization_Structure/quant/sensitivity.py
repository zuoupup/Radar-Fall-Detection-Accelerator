import torch
import torch.nn as nn
import copy
from .fixed import FixedQuantize
from Custom_Quantization_Structure.utils.observer import MinMaxObserver
from Custom_Quantization_Structure.utils.prepare import prepare_for_qconfig
from Custom_Quantization_Structure.utils.state import enable_calibration, enable_fixed_quantization

def compute_sensitivity(model, dataloader, device="cuda"):
    """
    计算模型不同层的量化敏感度
    :param model: 原始 FP32 模型
    :param dataloader: 测试数据
    :param device: 计算设备
    :return: 每个层的敏感度字典 {layer_name: sensitivity_value}
    """
    model = model.to(device).eval()
    base_model = copy.deepcopy(model)  # 备份 FP32 模型

    sensitivity = {}

    for name, module in model.named_modules():
        if isinstance(module, nn.Conv1d):  # 仅针对卷积层分析
            # 备份原始参数
            original_weight = module.weight.data.clone()

            # **模拟 per-tensor 量化**
            per_tensor_quant = FixedQuantize.with_args(observer=MinMaxObserver())()
            module.weight.data = per_tensor_quant(module.weight.data)

            # 计算量化后误差
            with torch.no_grad():
                base_output, quant_output = [], []
                for data, _ in dataloader:
                    data = data.to(device)
                    base_output.append(base_model(data).detach())
                    quant_output.append(model(data).detach())

                base_output = torch.cat(base_output, dim=0)
                quant_output = torch.cat(quant_output, dim=0)

                # 计算均方误差（MSE）作为敏感度指标
                sensitivity_value = torch.mean((base_output - quant_output) ** 2).item()
                sensitivity[name] = sensitivity_value

            # 恢复原始参数
            module.weight.data = original_weight

    return sensitivity
