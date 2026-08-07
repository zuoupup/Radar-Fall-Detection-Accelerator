# Train_QAT.py
import os
import copy
from collections import deque

import torch
import torch.nn as nn
import torch.optim as optim
import torch.quantization.quantize_fx as quantize_fx
from torch.utils.data import DataLoader

# === 你的工程内模块 ===
from Dataset_reader import Fall_Dataset
from network.Network9 import RDTNet
from Function import BCEFocalLoss, seed_setting

# === 自定义量化模块（保持不变） ===
from Custom_Quantization_Structure import GlobalConfig, Scale
from Custom_Quantization_Structure.utils.prepare import prepare_for_qconfig
from Custom_Quantization_Structure.utils.state import (
    enable_calibration, enable_auto_quantization, enable_fixed_quantization
)
from Custom_Quantization_Structure.utils.observer import *
from Custom_Quantization_Structure.quant import QuantizeBase


# --------------------------
# 基本设置
# --------------------------
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

seed_setting(11)  # 与原训练脚本一致
channel_list = [[1, 4, 8, 16, 32], [32, 32, 32]]
pretrained_path = "./model/RDTNet_model7_epoch197.pth"

train_list = "../list/train2.txt"
test_list  = "../list/test2.txt"

batch_size = 128
epochs = 200
lr = 1e-3
save_dir = "./Qat_Train"
ckpt_path = os.path.join(save_dir, "qat_RDTNet_model9_0322_vote_PC_W8.pth")


# --------------------------
# 工具函数
# --------------------------
def _safe_div(numer, denom):
    return float(numer) / denom if denom != 0 else 0.0


def temporal_majority_vote(preds, window_size=5, threshold=3, init_mode='raw'):
    """
    对连续输出做时序多数投票平滑
    preds: 1D tensor/list，元素为 0 或 1
    window_size: 滑动窗口长度，默认 5
    threshold: 判为 fall 的最低票数，默认 3
    init_mode:
        'raw'      -> 前几帧不足5帧时，直接输出原始预测
        'majority' -> 前几帧不足5帧时，对已有帧做多数表决
    """
    if isinstance(preds, torch.Tensor):
        preds_list = preds.detach().cpu().view(-1).tolist()
    else:
        preds_list = list(preds)

    voted = []
    buffer = deque(maxlen=window_size)

    for p in preds_list:
        buffer.append(int(p))

        if len(buffer) < window_size:
            if init_mode == 'majority':
                out = 1 if sum(buffer) >= (len(buffer) + 1) // 2 else 0
            else:
                out = int(p)
        else:
            out = 1 if sum(buffer) >= threshold else 0

        voted.append(out)

    return torch.tensor(voted, dtype=torch.long)


# --------------------------
# 数据
# --------------------------
def load_data(batch_size: int):
    train_dataset = Fall_Dataset(train_list)
    test_dataset  = Fall_Dataset(test_list)

    # 训练仍然打乱，用于梯度优化
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, drop_last=False)

    # 如果你想看训练集“投票后”的指标，必须顺序读取
    train_eval_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=False, drop_last=False)

    # 测试/验证必须保持时序顺序，否则投票失效
    test_loader  = DataLoader(test_dataset, batch_size=batch_size, shuffle=False, drop_last=False)

    return train_loader, train_eval_loader, test_loader


# --------------------------
# 输入整理：把 (B,16,62,50) 或 (B,16,1,62,50)
# 变成 (B*16,1,62,50)，同时返回 B（样本数）
# --------------------------
def _flatten_segments(x: torch.Tensor):
    if x.dim() == 4:             # (B,16,62,50)
        x = x.unsqueeze(2)       # -> (B,16,1,62,50)
    elif x.dim() == 5:           # (B,16,1,62,50)
        pass
    else:
        raise ValueError(f"Unexpected input dim: {x.shape}")
    B = x.shape[0]
    x = x.float().view(B * 16, 1, 62, 50)
    return x, B


# --------------------------
# 训练（仍然用原始输出算 loss，不把投票并入反传）
# --------------------------
def train_epoch(model, loader, device, optimizer, scheduler, criterion, epoch):
    model.train()
    running_loss, seen, correct = 0.0, 0, 0

    for bidx, (inputs, labels, _) in enumerate(loader):
        segs, B = _flatten_segments(inputs)
        segs = segs.to(device)
        labels = labels.to(device).view(-1)

        optimizer.zero_grad()
        logits = model(segs).view(-1)
        labels_loss = labels.view_as(logits).float()

        loss = criterion(logits, labels_loss)
        loss.backward()
        optimizer.step()
        scheduler.step()

        running_loss += loss.item()
        preds = (logits > 0.5).long().view_as(labels)
        correct += (preds == labels.long()).sum().item()
        seen += B

        if bidx % max(1, len(loader) // 5) == 0:
            print(f"Train Epoch {epoch} [{seen}/{len(loader.dataset)}] "
                  f"Loss: {loss.item():.6f}  LR: {optimizer.param_groups[0]['lr']:.5e}")

    avg_loss = running_loss / max(1, len(loader))
    acc = 100.0 * correct / max(1, seen)
    print(f"[Train-Raw] loss={avg_loss:.6f}  acc={acc:.2f}%")
    return avg_loss, acc


# --------------------------
# 评估（加入5帧3票投票）
# 说明：
# 1) loss 仍基于 raw logits
# 2) acc / precision / recall / specificity / f1 / fall_acc 基于投票后结果
# --------------------------
@torch.no_grad()
def evaluate_with_vote(model, loader, device, criterion=None,
                       vote_window=5, vote_threshold=3, init_mode='raw'):
    model.eval()

    classes = ['non-fall', 'fall']
    correct_pred = {classname: 0 for classname in classes}
    total_pred = {classname: 0 for classname in classes}

    total_loss = 0.0
    all_probs = []
    all_raw_preds = []
    all_tgts = []

    for inputs, labels, _ in loader:
        segs, B = _flatten_segments(inputs)
        segs = segs.to(device)
        labels = labels.to(device).view(-1)

        logits = model(segs).view(-1)
        labels_loss = labels.view_as(logits).float()

        if criterion is not None:
            total_loss += criterion(logits, labels_loss).item()

        probs = logits.detach()
        raw_preds = (probs > 0.5).long().view(-1)
        tgts = labels.long().view(-1)

        all_probs.append(probs.cpu())
        all_raw_preds.append(raw_preds.cpu())
        all_tgts.append(tgts.cpu())

    all_probs = torch.cat(all_probs, dim=0)
    all_raw_preds = torch.cat(all_raw_preds, dim=0)
    all_tgts = torch.cat(all_tgts, dim=0)

    # 5帧3票投票
    all_preds = temporal_majority_vote(
        all_raw_preds,
        window_size=vote_window,
        threshold=vote_threshold,
        init_mode=init_mode
    )

    sum_acc = (all_preds == all_tgts).sum().item()

    for label, pred in zip(all_tgts, all_preds):
        if label == pred:
            correct_pred[classes[int(label)]] += 1
        total_pred[classes[int(label)]] += 1

    TP = int(((all_preds == 1) & (all_tgts == 1)).sum().item())
    TN = int(((all_preds == 0) & (all_tgts == 0)).sum().item())
    FP = int(((all_preds == 1) & (all_tgts == 0)).sum().item())
    FN = int(((all_preds == 0) & (all_tgts == 1)).sum().item())

    avg_acc_cls = 0.0
    fall_acc = 0.0

    for classname, correct_count in correct_pred.items():
        if total_pred[classname] == 0:
            accur = 0.0
        else:
            accur = 100.0 * float(correct_count) / total_pred[classname]
        avg_acc_cls += accur
        print("Accuracy for class {:8s} is: {:.2f}%({}/{})".format(
            classname, accur, correct_count, total_pred[classname]
        ))
        if classname == 'fall':
            fall_acc = accur

    avg_acc_cls /= len(classes)
    test_acc = 100.0 * sum_acc / max(1, len(all_tgts))

    precision = _safe_div(TP, TP + FP)
    recall = _safe_div(TP, TP + FN)
    specificity = _safe_div(TN, TN + FP)
    f1 = _safe_div(2 * precision * recall, precision + recall)

    print(f"[Eval-Vote] acc={test_acc:.4f}%  avg_cls_acc={avg_acc_cls:.2f}%")
    print(f"Precision:   {precision:.4f}")
    print(f"Recall:      {recall:.4f}")
    print(f"Specificity: {specificity:.4f}")
    print(f"F1-Score:    {f1:.4f}")
    print("# ---------------------------------------------------- #")

    avg_loss = None
    if criterion is not None:
        avg_loss = total_loss / max(1, len(loader))
        print(f"[Eval-RawLoss] loss={avg_loss:.6f}")

    metrics = {
        "acc": test_acc,
        "fall_acc": fall_acc,
        "avg_cls_acc": avg_acc_cls,
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1": f1,
        "loss": avg_loss,
    }
    return metrics


# --------------------------
# 校准（只跑前向以喂 observer）
# --------------------------
@torch.no_grad()
def calibration(model, loader, device):
    model.eval()
    for bidx, (inputs, _, _) in enumerate(loader):
        segs, _ = _flatten_segments(inputs)
        segs = segs.to(device)
        _ = model(segs)


# --------------------------
# 自定义量化配置（按你之前的设置）
# --------------------------
def custom_quant_config(name, m: nn.Module):
    print(f"[Quant Config] {name}")
    cfg = GlobalConfig()
    cfg.x_quant_bits = cfg.y_quant_bits = 8
    cfg.w_quant_bits = 8
    cfg.symmetry     = False
    cfg.power_of_2   = True
    cfg.act    = Scale.Fixed
    cfg.weight = Scale.Fixed
    cfg.per_channel = True
    return cfg


# --------------------------
# 加载预训练权重（兼容不同 torch 版本）
# --------------------------
def load_state_dict_safely(model, path):
    try:
        sd = torch.load(path, map_location="cpu", weights_only=True)
    except TypeError:
        sd = torch.load(path, map_location="cpu")
    model.load_state_dict(sd)


# --------------------------
# 主流程
# --------------------------
def quantized_training():
    os.makedirs(save_dir, exist_ok=True)
    train_loader, train_eval_loader, test_loader = load_data(batch_size)

    # 浮点模型
    fp_model = RDTNet(channel_list).to(device)
    load_state_dict_safely(fp_model, pretrained_path)

    print("==> FP32 baseline evaluation (with vote)")
    evaluate_with_vote(fp_model, test_loader, device, criterion=None)

    # 融合并准备量化
    model_to_quantize = quantize_fx.fuse_fx(fp_model.eval()).to(device)
    q_model = prepare_for_qconfig(model_to_quantize, custom_quant_config).to(device)

    # 校准
    enable_calibration(q_model)
    print("==> Calibration ...")
    calibration(q_model, train_loader, device)

    # 打开量化（伪量化）
    enable_fixed_quantization(q_model)
    print("==> Post-calibration eval (with vote)")
    evaluate_with_vote(q_model, test_loader, device, criterion=None)

    # QAT训练
    optimizer = optim.AdamW(q_model.parameters(), lr=lr, weight_decay=1e-4)
    steps_per_epoch = len(train_loader)
    scheduler = optim.lr_scheduler.OneCycleLR(
        optimizer, max_lr=lr, epochs=epochs, steps_per_epoch=steps_per_epoch
    )
    criterion = BCEFocalLoss(alpha=0.33)

    best_acc = 0.0
    best_fall_acc = 0.0
    best_state = copy.deepcopy(q_model.state_dict())

    print("==> Start QAT")
    for epoch in range(epochs):
        if epoch == 10:
            torch.backends.cudnn.deterministic = False
            torch.backends.cudnn.benchmark = True

        # 训练：loss仍用raw logits
        train_epoch(q_model, train_loader, device, optimizer, scheduler, criterion, epoch)

        # 可选：看一下训练集顺序评估下的投票效果（不参与反传）
        print("==> Train-set ordered evaluation with vote")
        _ = evaluate_with_vote(q_model, train_eval_loader, device, criterion=None)

        # 测试集投票评估（用于选最优模型）
        print("==> Test-set evaluation with vote")
        metrics = evaluate_with_vote(q_model, test_loader, device, criterion=criterion)

        acc = metrics["acc"]
        fall_acc = metrics["fall_acc"]

        # 与你原训练脚本一致的保存逻辑
        if best_acc < 99:
            if acc > best_acc:
                best_acc = acc
                best_fall_acc = fall_acc
                best_state = copy.deepcopy(q_model.state_dict())
                torch.save(best_state, ckpt_path)
                print(f"[QAT] saving model (Acc rise) -> {ckpt_path}")
            elif abs(acc - best_acc) < 1e-5 and fall_acc > best_fall_acc:
                best_fall_acc = fall_acc
                best_state = copy.deepcopy(q_model.state_dict())
                torch.save(best_state, ckpt_path)
                print(f"[QAT] saving model (Fall acc rise) -> {ckpt_path}")
        else:
            if (best_acc >= 99) and (fall_acc > best_fall_acc) and (acc >= 99):
                best_acc = acc
                best_fall_acc = fall_acc
                best_state = copy.deepcopy(q_model.state_dict())
                torch.save(best_state, ckpt_path)
                print(f"[QAT] saving model (Fall acc rise) -> {ckpt_path}")
            elif abs(fall_acc - best_fall_acc) < 1e-5 and acc > best_acc:
                best_acc = acc
                best_fall_acc = fall_acc
                best_state = copy.deepcopy(q_model.state_dict())
                torch.save(best_state, ckpt_path)
                print(f"[QAT] saving model (Acc rise) -> {ckpt_path}")

        print(f"[QAT] Best Acc: {best_acc:.4f}  Best Fall Acc: {best_fall_acc:.4f}")

    print(f"==> Final Best QAT Acc: {best_acc:.4f}")
    print(f"==> Final Best QAT Fall Acc: {best_fall_acc:.4f}")

    # 固定量化（导出/推理前）
    q_model.load_state_dict(best_state)
    enable_fixed_quantization(q_model)
    print("==> Fixed-quant model ready.")


if __name__ == "__main__":
    quantized_training()
