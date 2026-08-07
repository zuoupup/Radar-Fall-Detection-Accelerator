import torch
from torch.nn import Module
from torch.quantization.observer import _with_args


class QuantizeBase(Module):
    def __init__(self, observer):
        super().__init__()
        self.quant_enabled = torch.tensor([1], dtype=torch.uint8)
        self.statistics_enabled = torch.tensor([1], dtype=torch.uint8)
        self.getscale_enabled = torch.tensor([1], dtype=torch.uint8)

        self.observer = observer
        self.quant_min = self.observer.quant_min
        self.quant_max = self.observer.quant_max
        assert self.quant_min <= self.quant_max, \
            'quant_min must be less than or equal to quant_max'
        self.is_per_channel = self.observer.per_channel
        self.is_symmetry = self.observer.symmetry
        self.pot_scale = self.observer.pot_scale
        self.ch_axis = self.observer.ch_axis

    def forward(self, x):
        pass

    def calculate_qparams(self,mode):
        return self.observer.calculate_qparams(mode)

    def enable_quant(self, enabled: bool = True) -> None:
        self.quant_enabled[0] = 1 if enabled else 0

    def disable_quant(self):
        self.enable_quant(False)

    def enable_statistics(self, enabled: bool = True) -> None:
        self.statistics_enabled[0] = 1 if enabled else 0

    def disable_statistics(self):
        self.enable_statistics(False)

    def enable_getscale(self, enabled: bool = True) -> None:
        self.getscale_enabled[0] = 1 if enabled else 0

    def disable_getscale(self):
        self.enable_getscale(False)

    with_args = classmethod(_with_args)