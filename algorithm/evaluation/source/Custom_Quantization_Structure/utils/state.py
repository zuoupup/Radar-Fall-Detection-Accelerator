from Custom_Quantization_Structure.quant import QuantizeBase


def disable_all(model):
    for name, submodule in model.named_modules():
        if isinstance(submodule, QuantizeBase):
            submodule.disable_statistics()
            submodule.disable_getscale()
            submodule.disable_quant()

def enable_all(model):
    for name, submodule in model.named_modules():
        if isinstance(submodule, QuantizeBase):
            submodule.enable_statistics()
            submodule.enable_getscale()
            submodule.enable_quant()

def enable_fixed_quantization(model):
    for name, submodule in model.named_modules():
        if isinstance(submodule, QuantizeBase):
            submodule.disable_statistics()
            submodule.disable_getscale()
            submodule.enable_quant()

def enable_auto_quantization(model):
    for name, submodule in model.named_modules():
        if isinstance(submodule, QuantizeBase):
            submodule.enable_statistics()
            submodule.enable_getscale()
            submodule.enable_quant()

def enable_calibration(model):
    for name, submodule in model.named_modules():
        if isinstance(submodule, QuantizeBase):
            submodule.enable_statistics()
            submodule.enable_getscale()
            submodule.disable_quant()
