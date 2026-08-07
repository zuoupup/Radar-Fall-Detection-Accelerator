from enum import Enum
from .defs import SingletonMeta
import torch

class Scale(Enum):
    Fixed   = 1
    LSQ     = 2
    OPOT    = 3
    POT     = 4
    DSHIFT     = 5
    FixedNozero = 6

class Observer(Enum):
    FALSE     = 1
    MINMAX    = 2
    EMAMINMAX = 3


class GlobalConfig():

    # add per-channel & asymmetric
    _per_channel = False
    _symmetry = True
    _power_of_2 = False
    # _adap_pot = False
    # _scale = Scale.Fixed
    _act = Scale.Fixed
    _weight = Scale.POT

    _x_quant_bits = 8
    _w_quant_bits = 8
    _y_quant_bits = 8

    # ----------------------------
    @property
    def per_channel(self):
        return self._per_channel

    @per_channel.setter
    def per_channel(self, value):
        self._per_channel = value

    @property
    def symmetry(self):
        return self._symmetry

    @symmetry.setter
    def symmetry(self, value):
        self._symmetry = value

    @property
    def power_of_2(self):
        return self._power_of_2

    @power_of_2.setter
    def power_of_2(self, value):
        self._power_of_2 = value

    # @property
    # def scale(self):
    #     return self._scale

    # @scale.setter
    # def scale(self, value):
    #     self._scale = value

    @property
    def act(self):
        return self._act

    @act.setter
    def act(self, value):
        self._act = value

    @property
    def weight(self):
        return self._weight

    @weight.setter
    def weight(self, value):
        self._weight = value

    @property
    def w_quant_bits(self):
        return self._w_quant_bits

    @w_quant_bits.setter
    def w_quant_bits(self, value):
        assert isinstance(value, int) , "w_quant_bits type error"
        self._w_quant_bits = value

    @property
    def x_quant_bits(self):
        return self._x_quant_bits

    @x_quant_bits.setter
    def x_quant_bits(self, value):
        assert isinstance(value, int) , "x_quant_bits type error"
        self._x_quant_bits = value

    @property
    def y_quant_bits(self):
        return self._y_quant_bits

    @y_quant_bits.setter
    def y_quant_bits(self, value):
        assert isinstance(value, int) , "y_quant_bits type error"
        self._y_quant_bits = value

    def __str__(self):
        ret_str = "------------------GlobalConfig ----------------" + "\n"
        ret_str += "per_channel:           " + str(self.per_channel) + "\n"
        ret_str += "symmetry:              " + str(self.symmetry) + "\n"
        # ret_str += "scale:                 " + str(self.scale) + "\n"
        ret_str += "act:                 " + str(self.act) + "\n"
        ret_str += "weight:                 " + str(self.weight) + "\n"
        ret_str += "x_quant_bits:          " + str(self.x_quant_bits) + "\n"
        ret_str += "w_quant_bits:          " + str(self.w_quant_bits) + "\n"
        ret_str += "y_quant_bits:          " + str(self.y_quant_bits) + "\n"
        ret_str += "------------------------------------------" + "\n"
        return ret_str
