import torch.nn
from torch import nn
from torchsummary import summary

dropout_rate = 0.5

class Conv1D_Module_2(nn.Module):
    def __init__(self, channels_block, group_num=4) -> None:
        super().__init__()
        self.group_conv1 = nn.Sequential(
            nn.Conv1d(in_channels=channels_block[0],
                      out_channels=channels_block[1],
                      groups=int(channels_block[0]/group_num),
                      kernel_size=3,
                      bias=True),
            nn.BatchNorm1d(channels_block[1]),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2)
        )
        self.group_conv2 = nn.Sequential(
            nn.Conv1d(in_channels=channels_block[1],
                      out_channels=channels_block[2],
                      groups=int(channels_block[1]/group_num),
                      kernel_size=3,
                      bias=True),
            nn.BatchNorm1d(channels_block[2]),
            nn.ReLU(),
            nn.AvgPool1d(kernel_size=4)
        )

        self.flatten = nn.Flatten()
        self.dropout = nn.Dropout(dropout_rate)
        self.fc1 = nn.Linear(channels_block[2], 32, bias=True)
        self.fc2 = nn.Linear(32, 1, bias=True)

    def forward(self, input):
        output = self.group_conv1(input)
        output = self.group_conv2(output)
        output = self.flatten(output)
        output = self.dropout(output)
        output = self.fc1(output)
        output = self.dropout(output)
        output = self.fc2(output)

        return output

class Conv2D_Module_5(nn.Module):
    def __init__(self, channels_block, group_num=4) -> None:
        super().__init__()
        self.conv1 = nn.Sequential(
            nn.Conv2d(in_channels=channels_block[0],
                      out_channels=channels_block[1],
                      kernel_size=3,
                      padding='same',
                      bias=True),
            nn.BatchNorm2d(channels_block[1]),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2)
        )
        self.group_conv1 = nn.Sequential(
            nn.Conv2d(channels_block[1], channels_block[2], kernel_size=3, stride=1, padding='same',
                      groups=int(channels_block[1]/group_num), bias=True),
            nn.BatchNorm2d(channels_block[2]),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2)
        )
        self.group_conv2 = nn.Sequential(
            nn.Conv2d(channels_block[2], channels_block[3], kernel_size=3, stride=1, padding='same',
                      groups=int(channels_block[2]/group_num), bias=True),
            nn.BatchNorm2d(channels_block[3]),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2)
        )
        self.group_conv3 = nn.Sequential(
            nn.Conv2d(channels_block[3], channels_block[4], kernel_size=3, stride=1, padding='same',
                      groups=int(channels_block[3]/group_num), bias=True),
            nn.BatchNorm2d(channels_block[4]),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=2))
            # nn.AdaptiveAvgPool2d((1,1)))
        self.flatten = nn.Flatten()

    def forward(self, input):
        output = self.conv1(input)
        output = self.group_conv1(output)
        # print(output.shape)
        output = self.group_conv2(output)
        output = self.group_conv3(output)
        # print(output.shape)
        output = output.mean(dim=-1)
        # print(output.shape)
        output = output.mean(dim=-1)
        # print(output.shape)
        return output

class RDTNet(nn.Module):
    def __init__(self, channels_block) -> None:
        super().__init__()

        self.Conv2D_Net = Conv2D_Module_5(channels_block[0])
        self.Conv1D_Net = Conv1D_Module_2(channels_block[1])
        self.feature_num = channels_block[1][0]

    def forward(self, inputs):
        data = self.Conv2D_Net(inputs)
        # data = torch.reshape(data, (-1, self.feature_num, 16))
        data = torch.reshape(data, (-1, self.feature_num, 16))
        output = self.Conv1D_Net(data)
        output = torch.sigmoid(output)

        return output

if __name__ == '__main__':
    channel_list = [[1, 4, 8, 16, 32], [32, 32, 32]]
    model_2D = Conv2D_Module_5(channel_list[0])
    model_1D = Conv1D_Module_2(channel_list[1])
    summary(model_2D.to('cuda'), (1, 62, 50))
    summary(model_1D.to('cuda'), (32, 16))
    # summary(model_2D, (1, 62, 50))
    # summary(model_1D, (32, 16))
