import torch
from torch.utils.data import DataLoader, TensorDataset
import torch.nn.functional as F
import os
import numpy as np
import argparse
from pathlib import Path
from Dataset_reader import Fall_Dataset

EXPORT_DIR = Path("exported_parameters")


def _quantize_per_tensor(x, scale, zero_point, quant_min, quant_max):
    x_int = torch.round(x / scale) + zero_point
    return torch.clamp(x_int, quant_min, quant_max)

def _quantize_with_scale_vector(x, scale, zero_point, ch_axis, quant_min, quant_max):
    if not isinstance(scale, torch.Tensor):
        scale = torch.tensor(scale, dtype=torch.float32, device=x.device)
    if not isinstance(zero_point, torch.Tensor):
        zero_point = torch.tensor(zero_point, dtype=torch.float32, device=x.device)

    zero_point = zero_point.to(x.device)
    new_shape = [1] * x.dim()
    new_shape[ch_axis] = -1
    scale = scale.view(*new_shape)
    zero_point = zero_point.view(*new_shape)

    x_int = torch.round(x / scale) + zero_point
    x_quant = torch.clamp(x_int, quant_min, quant_max)
    return x_quant

def save_tensor_to_txt(tensor, filename, kernel_size=None, channel_order=None, layer_name=None, is_output=False):
    tensor_np = tensor.detach().cpu().numpy()  # 建议加 detach()

    # 只在有空间维时才裁切 kernel；1D:(Cout,Cin,K)->3维；2D:(Cout,Cin,kH,kW)->4维
    if kernel_size is not None and tensor_np.ndim >= 3:
        folded_size = (int(kernel_size) // 2) + 1
        if tensor_np.ndim == 3:
            tensor_np = tensor_np[:, :, :folded_size]                # 1D 卷积核
        elif tensor_np.ndim == 4:
            tensor_np = tensor_np[:, :, :folded_size, :folded_size]  # 2D 卷积核

    if channel_order is not None:
        tensor_np = tensor_np[channel_order]

    with open(filename, 'w') as file:
        if is_output and layer_name is not None:
            file.write(f"Layer: {layer_name}\n")

        # 支持 4D/3D 输出分通道保存，其它维度直接展平
        if tensor_np.ndim == 4:
            N, C, H, W = tensor_np.shape
            for n in range(N):
                if is_output: file.write(f"Sample {n}:\n")
                for c in range(C):
                    if is_output: file.write(f"Channel {c}:\n")
                    np.savetxt(file, tensor_np[n, c].reshape(-1), fmt='%.6f')
                    if is_output: file.write("\n")
                if is_output: file.write("\n")
        elif tensor_np.ndim == 3:
            N, C, _ = tensor_np.shape
            for n in range(N):
                if is_output: file.write(f"Sample {n}:\n")
                for c in range(C):
                    if is_output: file.write(f"Channel {c}:\n")
                    np.savetxt(file, tensor_np[n, c].reshape(-1), fmt='%.6f')
                    if is_output: file.write("\n")
                if is_output: file.write("\n")
        else:
            np.savetxt(file, tensor_np.reshape(-1), fmt='%.6f')


def test(test_loader, device, weight, bias, input_scale, weight_scale,input_zero_point,output_scale,output_zero_point):
    correct = 0
    with torch.no_grad():
        for data, target in test_loader:
            data, target = data.to(device), target.to(device)
            output = model(data, weight, bias, input_scale, weight_scale,input_zero_point,output_scale,output_zero_point)
            _, preds = torch.max(output, 1)
            correct += preds.eq(target.view_as(preds)).sum().item()
        acc = 100 * float(correct / len(test_loader.dataset))
    print('\n Accuracy is {:.1f}% ({}/{})\n'.format(acc, correct, len(test_loader.dataset)))
    return acc

def model(x, weight, bias, input_scale, weight_scale, input_zero_point,output_scale,output_zero_point):
    a_q_min = 0
    a_q_max = 255
    q_min = -8
    q_max = 7

    if x.dim() == 5:
        B, C, T, H, W = x.shape
        x = x.permute(0, 2, 1, 3, 4).reshape(B * T, C, H, W)  # (B*T, C, H, W)
    elif x.dim() == 4:
        B, C, H, W = x.shape
        T = 1
    else:
        raise RuntimeError(f"Unexpected input shape: {x.shape}")

    save_dir = str(EXPORT_DIR)
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    # --------------------------------------------------------------------------第一层-标准卷积-----------------------------------------------------------------------
    i = 0

    if not isinstance(input_zero_point[i], torch.Tensor):
        input_zero_point[i] = torch.tensor(input_zero_point[i], dtype=torch.float32, device=x.device)

    if not isinstance(output_zero_point[i], torch.Tensor):
        output_zero_point[i] = torch.tensor(output_zero_point[i], dtype=torch.float32, device=x.device)

    x_quant = _quantize_per_tensor(x, input_scale[i], input_zero_point[i], a_q_min, a_q_max)
    save_tensor_to_txt(x_quant, f'{save_dir}/layer_{i}_input.txt', is_output=False)

    w_quant = _quantize_with_scale_vector(weight[i], weight_scale[i], 0, 0, q_min, q_max)
    save_tensor_to_txt(w_quant, f'{save_dir}/layer_{i}_weight.txt',  is_output=False)

    b_quant = _quantize_with_scale_vector(bias[i], weight_scale[i] * input_scale[i], 0, 0, -2 ** 31, 2 ** 31 - 1)

    Z0 = input_zero_point[i]
    M0 = (w_quant * Z0.view(1, -1, 1, 1)).sum(dim=(1, 2, 3))
    b_quant = b_quant - M0
    save_tensor_to_txt(b_quant, f'{save_dir}/layer_{i}_bias.txt', is_output=False)

    conv1_out = F.conv2d(x_quant, weight=w_quant, bias=b_quant, padding='same')
    conv1_out = F.relu(conv1_out)
    save_tensor_to_txt(conv1_out, f'{save_dir}/layer_{i}_output_unscaled_unmaxpool.txt', is_output=False)

    S1 = weight_scale[i] * input_scale[i] #融合量化因子
    S2 = input_scale[i+1]
    S3 = S1/S2
    S3= S3.view(1,-1, 1,1)
    save_tensor_to_txt(S3, f'{save_dir}/layer_{i}_scale_parameters.txt', is_output=False)

    conv1_out =  torch.floor(conv1_out*(S3))
    conv1_out = torch.clamp(conv1_out,a_q_min,a_q_max)

    conv2_input = F.max_pool2d(conv1_out, kernel_size=2)
    save_tensor_to_txt(conv2_input, f'{save_dir}/layer_{i}_output.txt', is_output=True)
    #---------------------------------------------------------------------------------------------------------------------------------------------

    #----------------------------------------------------------------------第二层分组卷积------------------------------------------------------------
    i = 1
    w_quant = _quantize_with_scale_vector(weight[i], weight_scale[i], 0, 0, q_min, q_max)
    save_tensor_to_txt(w_quant, f'{save_dir}/layer_{i}_weight.txt', is_output=False)

    b_quant = _quantize_with_scale_vector(bias[i], weight_scale[i] * input_scale[i], 0, 0, -2 ** 31, 2 ** 31 - 1)
    save_tensor_to_txt(b_quant, f'{save_dir}/layer_{i}_bias.txt', is_output=False)

    conv2_out = F.conv2d(conv2_input, weight=w_quant, bias=b_quant, stride=1, padding='same',groups=1)
    conv2_out = F.relu(conv2_out)
    save_tensor_to_txt(conv2_out, f'{save_dir}/layer_{i}_output_unscaled_unmaxpool.txt', is_output=False)

    S1_1 = weight_scale[i] * input_scale[i]#融合量化因子
    S2_1 = input_scale[i+1]
    S3_1 = S1_1/S2_1
    S3_1= S3_1.view(1,-1, 1,1)
    save_tensor_to_txt(S3_1, f'{save_dir}/layer_{i}_scale_parameters.txt')

    conv2_out =  torch.floor(conv2_out*(S3_1))
    conv2_out = torch.clamp(conv2_out,a_q_min,a_q_max)
    conv3_input = F.max_pool2d(conv2_out, kernel_size=2)
    save_tensor_to_txt(conv3_input, f'{save_dir}/layer_{i}_output.txt', is_output=False)
    #----------------------------------------------------------------------第三层分组卷积------------------------------------------------------------
    i = 2

    w_quant = _quantize_with_scale_vector(weight[i], weight_scale[i], 0, 0, q_min, q_max)
    save_tensor_to_txt(w_quant, f'{save_dir}/layer_{i}_weight.txt', is_output=False)

    b_quant = _quantize_with_scale_vector(bias[i], weight_scale[i] * input_scale[i], 0, 0, -2 ** 31, 2 ** 31 - 1)
    save_tensor_to_txt(b_quant, f'{save_dir}/layer_{i}_bias.txt', is_output=False)

    conv3_out = F.conv2d(conv3_input, weight=w_quant, bias=b_quant, stride=1, padding='same',groups=2)
    conv3_out = F.relu(conv3_out)
    save_tensor_to_txt(conv3_out, f'{save_dir}/layer_{i}_output_unscaled_unmaxpool.txt', is_output=False)

    S1_2 = weight_scale[i] * input_scale[i]#融合量化因子
    S2_2 = input_scale[i+1]
    S3_2 = S1_2/S2_2
    S3_2= S3_2.view(1,-1,1,1)
    save_tensor_to_txt(S3_2, f'{save_dir}/layer_{i}_scale_parameters.txt')

    conv3_out =  torch.floor(conv3_out*(S3_2))
    conv3_out = torch.clamp(conv3_out,a_q_min,a_q_max)
    conv4_input = F.max_pool2d(conv3_out, kernel_size=2)
    save_tensor_to_txt(conv4_input, f'{save_dir}/layer_{i}_output.txt', is_output=False)
    #----------------------------------------------------------------------------------------------------------------------------------------------------------------------------

    #----------------------------------------------------------------------第四层卷积------------------------------------------------------------
    i = 3
    w_quant = _quantize_with_scale_vector(weight[i], weight_scale[i], 0, 0, q_min, q_max)
    save_tensor_to_txt(w_quant, f'{save_dir}/layer_{i}_weight.txt', is_output=False)

    b_quant = _quantize_with_scale_vector(bias[i], weight_scale[i] * input_scale[i], 0, 0, -2 ** 31, 2 ** 31 - 1)
    save_tensor_to_txt(b_quant, f'{save_dir}/layer_{i}_bias.txt', is_output=False)

    conv4_out = F.conv2d(conv4_input, weight=w_quant, bias=b_quant, stride=1, padding='same', groups=4)
    conv4_out = F.relu(conv4_out)
    save_tensor_to_txt(conv4_out, f'{save_dir}/layer_{i}_output_unscaled_unmaxpool.txt', is_output=False)

    S1_3 = weight_scale[i] * input_scale[i]
    S2_3 = input_scale[i+1]
    S3_3 = S1_3/S2_3
    S3_3= S3_3.view(1,-1,1,1)
    save_tensor_to_txt(S3_3, f'{save_dir}/layer_{i}_scale_parameters.txt')

    conv4_out =  torch.floor(conv4_out*(S3_3))
    conv5_input = torch.clamp(conv4_out,a_q_min,a_q_max)
    conv2d_output = F.max_pool2d(conv5_input, kernel_size=2)
    save_tensor_to_txt(conv2d_output, f'{save_dir}/layer_{i}_maxpoled_output.txt', is_output=False)
    conv2d_output = conv2d_output.mean(dim=-1).mean(dim=-1)
    conv2d_output = torch.floor(conv2d_output)
    save_tensor_to_txt(conv2d_output, f'{save_dir}/layer_{i}_output.txt', is_output=False)
    #---------------------------------------------------------------------------------------------------------------------------------------

    #----------------------------------------------------------------------一维卷积------------------------------------------------------------
    i = 4
    w_quant = _quantize_with_scale_vector(weight[i], weight_scale[i], 0, 0, q_min, q_max)
    save_tensor_to_txt(w_quant, f'{save_dir}/layer_{i}_weight.txt', is_output=False)

    b_quant = _quantize_with_scale_vector(bias[i], weight_scale[i] * input_scale[i], 0, 0, -2 ** 31, 2 ** 31 - 1)
    save_tensor_to_txt(b_quant, f'{save_dir}/layer_{i}_bias.txt', is_output=False)

    BT, C = conv2d_output.shape
    T = 16  # 你的帧数
    assert C == 32, f"C_out={C}和期望不一致"
    assert BT % T == 0, f"总帧数 {BT} 不能被 T={T} 整除"
    B = BT // T
    conv1d_input = conv2d_output.view(B, T, C).permute(0, 2, 1)

    conv1d_layer1 = F.conv1d(conv1d_input, weight=w_quant, bias=b_quant,groups=8)
    conv1d_layer1 = F.relu(conv1d_layer1)
    save_tensor_to_txt(conv1d_layer1, f'{save_dir}/layer_{i}_output_unscaled_unmaxpool.txt', is_output=False)

    S1_4 = weight_scale[i] * input_scale[i] #融合量化因子
    S2_4 = input_scale[i+1]
    S3_4 = S1_4/S2_4
    S3_4= S3_4.view(-1,1)
    save_tensor_to_txt(S3_4, f'{save_dir}/layer_{i}_scale_parameters.txt')

    conv1d_layer2 =  torch.floor(conv1d_layer1*(S3_4))
    conv1d_layer2 = torch.clamp(conv1d_layer2,a_q_min,a_q_max)
    conv1d_layer2 = F.max_pool1d(conv1d_layer2, kernel_size=2)
    save_tensor_to_txt(conv1d_layer2, f'{save_dir}/layer_{i}_output.txt', is_output=False)
    #---------------------------------------------------------------------------------------------------------------------------------------

    #----------------------------------------------------------------------第六层卷积------------------------------------------------------------
    i = 5

    w_quant = _quantize_with_scale_vector(weight[i], weight_scale[i], 0, 0, q_min, q_max)
    save_tensor_to_txt(w_quant, f'{save_dir}/layer_{i}_weight.txt', is_output=False)

    b_quant = _quantize_with_scale_vector(bias[i], weight_scale[i] * input_scale[i], 0, 0, -2 ** 31, 2 ** 31 - 1)
    save_tensor_to_txt(b_quant, f'{save_dir}/layer_{i}_bias.txt', is_output=False)

    conv1d_layer2 = F.conv1d(conv1d_layer2, weight=w_quant, bias=b_quant, groups=8)
    conv1d_layer3 = F.relu(conv1d_layer2)
    save_tensor_to_txt(conv1d_layer3, f'{save_dir}/layer_{i}_output_unscaled_unmaxpool.txt', is_output=False)

    S1_5 = weight_scale[i] * input_scale[i]
    S2_5 = input_scale[i+1]
    S3_5 = S1_5/S2_5
    S3_5= S3_5.view(-1,1)
    save_tensor_to_txt(S3_5, f'{save_dir}/layer_{i}_scale_parameters.txt')

    conv1d_layer3 =  torch.floor(conv1d_layer3*(S3_5))
    conv1d_fc1 = torch.clamp(conv1d_layer3,a_q_min,a_q_max)

    conv1d_fc1 = F.avg_pool1d(conv1d_fc1,kernel_size=4)
    save_tensor_to_txt(conv1d_fc1, f'{save_dir}/layer_{i}_output.txt', is_output=False)

    conv1d_fc1 = conv1d_fc1.view(conv1d_fc1.size(0), -1)
    save_tensor_to_txt(conv1d_fc1, f'{save_dir}/layer_{i}_reshape_output.txt', is_output=False)

    conv1d_fc1 = F.dropout(conv1d_fc1, p=0.3, training=False)
    #---------------------------------------------------------------------------------------------------------------------------------------

    #----------------------------------------------------------------------------------------------------------------------------------
    i = 6
    w_quant = _quantize_with_scale_vector(weight[i], weight_scale[i], 0, 0, q_min, q_max)
    save_tensor_to_txt(w_quant, f'{save_dir}/layer_{i}_weight.txt', is_output=False)

    b_quant = _quantize_with_scale_vector(bias[i], weight_scale[i] * input_scale[i], 0, 0, -2 ** 31, 2 ** 31 - 1)
    save_tensor_to_txt(b_quant, f'{save_dir}/layer_{i}_bias.txt', is_output=False)

    conv1d_fc1 = F.linear(conv1d_fc1, weight=w_quant, bias=b_quant)
    conv1d_fc1 = F.dropout(conv1d_fc1, p=0.3, training=False)
    save_tensor_to_txt(conv1d_fc1, f'{save_dir}/layer_{i}_fc1_output.txt', is_output=False)

    S1_6 = weight_scale[i] * input_scale[i]
    S2_6 = input_scale[i+1]
    S3_6 = S1_6/S2_6
    S3_6= S3_6.view(1,-1,)
    save_tensor_to_txt(S3_6, f'{save_dir}/layer_{i}_scale_parameters.txt')

    conv1d_fc2 = torch.floor(conv1d_fc1 * (S3_6))
    conv1d_fc2 = torch.clamp(conv1d_fc2, a_q_min, a_q_max)

    save_tensor_to_txt(conv1d_fc2, f'{save_dir}/layer_{i}_fc2_input.txt', is_output=False)

    #----------------------------------------------------------------------全连接层------------------------------------------------------------
    i = 7
    w_quant = _quantize_with_scale_vector(weight[i], weight_scale[i], 0, 0, q_min, q_max)
    save_tensor_to_txt(w_quant, f'{save_dir}/layer_{i}_weight.txt', is_output=False)

    b_quant = _quantize_with_scale_vector(bias[i], weight_scale[i] * input_scale[i], 0, 0, -2 ** 31, 2 ** 31 - 1)
    save_tensor_to_txt(b_quant, f'{save_dir}/layer_{i}_bias.txt', is_output=False)

    classified_out = F.linear(conv1d_fc2, weight=w_quant, bias=b_quant)

    S1_7 = weight_scale[i] * input_scale[i] #融合量化因子
    S2_7 = output_scale[i-7]
    S3_7= S1_7/S2_7
    save_tensor_to_txt(S3_7, f'{save_dir}/layer_{i}_scale_parameters.txt')

    classified_out =  torch.floor(classified_out*S3_7)+output_zero_point[i-7]
    classified_out = torch.clamp(classified_out,a_q_min,a_q_max)
    print(classified_out)
    print(output_zero_point[i-7])
    classified_out_ture = (classified_out-output_zero_point[i-7])*S2_7
    save_tensor_to_txt(classified_out_ture, f'{save_dir}/layer_{i}_last_output.txt', is_output=False)

    return classified_out_ture

def save_parameter():
    weight, bias, input_scale, weight_scale,output_scale = [], [], [], [], []
    input_zero_point,output_zero_point = [],[]

    weight.append(dict['Conv2D_Net.conv1.0.0.weight'])
    weight.append(dict['Conv2D_Net.group_conv1.0.0.weight'])
    weight.append(dict['Conv2D_Net.group_conv2.0.0.weight'])
    weight.append(dict['Conv2D_Net.group_conv3.0.0.weight'])
    weight.append(dict['Conv1D_Net.group_conv1.0.0.weight'])
    weight.append(dict['Conv1D_Net.group_conv2.0.0.weight'])
    weight.append(dict['Conv1D_Net.fc1.weight'])
    weight.append(dict['Conv1D_Net.fc2.weight'])

    bias.append(dict['Conv2D_Net.conv1.0.0.bias'])
    bias.append(dict['Conv2D_Net.group_conv1.0.0.bias'])
    bias.append(dict['Conv2D_Net.group_conv2.0.0.bias'])
    bias.append(dict['Conv2D_Net.group_conv3.0.0.bias'])
    bias.append(dict['Conv1D_Net.group_conv1.0.0.bias'])
    bias.append(dict['Conv1D_Net.group_conv2.0.0.bias'])
    bias.append(dict['Conv1D_Net.fc1.bias'])
    bias.append(dict['Conv1D_Net.fc2.bias'])

    weight_scale.append(dict['Conv2D_Net.conv1.0.0.weight_quant.scale'])
    weight_scale.append(dict['Conv2D_Net.group_conv1.0.0.weight_quant.scale'])
    weight_scale.append(dict['Conv2D_Net.group_conv2.0.0.weight_quant.scale'])
    weight_scale.append(dict['Conv2D_Net.group_conv3.0.0.weight_quant.scale'])
    weight_scale.append(dict['Conv1D_Net.group_conv1.0.0.weight_quant.scale'])
    weight_scale.append(dict['Conv1D_Net.group_conv2.0.0.weight_quant.scale'])
    weight_scale.append(dict['Conv1D_Net.fc1.weight_quant.scale'])
    weight_scale.append(dict['Conv1D_Net.fc2.weight_quant.scale'])

    input_scale.append(dict['Conv2D_Net.conv1.0.0.input_quant.scale'])
    input_scale.append(dict['Conv2D_Net.group_conv1.0.0.input_quant.scale'])
    input_scale.append(dict['Conv2D_Net.group_conv2.0.0.input_quant.scale'])
    input_scale.append(dict['Conv2D_Net.group_conv3.0.0.input_quant.scale'])
    input_scale.append(dict['Conv1D_Net.group_conv1.0.0.input_quant.scale'])
    input_scale.append(dict['Conv1D_Net.group_conv2.0.0.input_quant.scale'])
    input_scale.append(dict['Conv1D_Net.fc1.input_quant.scale'])
    input_scale.append(dict['Conv1D_Net.fc2.input_quant.scale'])

    input_zero_point.append(dict['Conv2D_Net.conv1.0.0.input_quant.zero_point'])
    input_zero_point.append(dict['Conv2D_Net.group_conv1.0.0.input_quant.zero_point'])
    input_zero_point.append(dict['Conv2D_Net.group_conv2.0.0.input_quant.zero_point'])
    input_zero_point.append(dict['Conv2D_Net.group_conv3.0.0.input_quant.zero_point'])
    input_zero_point.append(dict['Conv1D_Net.group_conv1.0.0.input_quant.zero_point'])
    input_zero_point.append(dict['Conv1D_Net.group_conv2.0.0.input_quant.zero_point'])
    input_zero_point.append(dict['Conv1D_Net.fc1.input_quant.zero_point'])
    input_zero_point.append(dict['Conv1D_Net.fc2.input_quant.zero_point'])

    output_scale.append(dict['Conv1D_Net.fc1.output_quant.scale'])
    output_scale.append(dict['Conv1D_Net.fc2.output_quant.scale'])
    output_zero_point.append(dict['Conv1D_Net.fc1.output_quant.zero_point'])
    output_zero_point.append(dict['Conv1D_Net.fc2.output_quant.zero_point'])

    return weight, bias, input_scale, weight_scale, input_zero_point,output_scale,output_zero_point

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export one 16-frame Light-STNet sample")
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--test-list", type=Path, required=True)
    parser.add_argument("--sample-index", type=int, default=10)
    parser.add_argument("--output-dir", type=Path, default=EXPORT_DIR)
    args = parser.parse_args()
    EXPORT_DIR = args.output_dir

    try:
        dict = torch.load(str(args.checkpoint), map_location="cpu", weights_only=True)
    except TypeError:
        dict = torch.load(str(args.checkpoint), map_location="cpu")
    weight, bias, input_scale, weight_scale, input_zero_point, output_scale, output_zero_point = save_parameter()

    k = args.sample_index
    test_dataset = Fall_Dataset(str(args.test_list))
    assert len(test_dataset) > k, f"数据集只有 {len(test_dataset)} 条，取不到第 {k} 条样本"

    # 3) 从 dataset 直接取样本（避免先拉 batch 再切片导致空数据）
    x, y, _ = test_dataset[k]   # 期望 x 最终为 (T, H, W) = (16, 62, 50)

    # 4) 转成 torch.Tensor（兼容 numpy / list）
    if isinstance(x, np.ndarray):
        x = torch.from_numpy(x)
    elif not isinstance(x, torch.Tensor):
        x = torch.tensor(x)

    # 5) 若维度是 (H, W, T) 则转到 (T, H, W)
    if x.dim() == 3 and x.shape[-1] == 16 and x.shape[0] != 16:
        x = x.permute(2, 0, 1).contiguous()

    # 6) 扩成 (B=1, C=1, T, H, W) 以匹配你的 model() 前端处理
    x = x.to(torch.float32).unsqueeze(0).unsqueeze(1)   # (1, 1, 16, 62, 50)
    y = torch.as_tensor(y, dtype=torch.long).view(1)    # (1,)

    # 7) 构造只含 1 条样本的 DataLoader（也可直接调用 model(x, ...)）
    one_ds = TensorDataset(x, y)
    one_loader = DataLoader(one_ds, batch_size=1, shuffle=False)

    # 8) 推理（你的 model() 内部已经保存各层输出到文件）
    test(one_loader, 'cpu', weight, bias, input_scale, weight_scale,
         input_zero_point, output_scale, output_zero_point)
