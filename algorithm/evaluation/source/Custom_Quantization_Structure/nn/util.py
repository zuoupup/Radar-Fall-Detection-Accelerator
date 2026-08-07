def floatToint_per_channel(x, scale, zero_point, ch_axis):
    new_shape = [1] * len(x.shape)
    new_shape[ch_axis] = x.shape[ch_axis]
    scale = scale.reshape(new_shape)
    zero_point = zero_point.reshape(new_shape)
    x_quant = (x / scale) + zero_point
    return x_quant

def floatToint_per_tensor(x, scale, zero_point):
    x_quant = (x / scale) + zero_point
    return x_quant

def intTofloat_per_channel(x_quant, scale, zero_point, ch_axis):
    new_shape = [1] * len(x_quant.shape)
    new_shape[ch_axis] = x_quant.shape[ch_axis]
    scale = scale.reshape(new_shape)
    zero_point = zero_point.reshape(new_shape)
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant

def intTofloat_per_tensor(x_quant, scale, zero_point):
    x_dequant = (x_quant - zero_point) * scale
    return x_dequant