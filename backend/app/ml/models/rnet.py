"""
R-Net: Residual CNN for historical document restoration.

Architecture:
- Feature extraction head with initial convolutions
- Stack of residual blocks for deep feature learning
- Restoration decoder with skip connections
- Output projection layer

This network learns to enhance faint text, recover character strokes,
improve edge continuity, and suppress background noise. It uses residual
connections to allow gradient flow through many layers, enabling the network
to learn subtle restoration patterns without losing spatial information.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional


class ResidualBlock(nn.Module):
    """
    Standard residual block with two conv layers, batch norm, and ReLU.
    The identity skip connection allows gradients to flow freely.
    """

    def __init__(self, channels: int, dropout: float = 0.0):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(channels, channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(channels),
            nn.ReLU(inplace=True),
            nn.Dropout2d(dropout) if dropout > 0 else nn.Identity(),
            nn.Conv2d(channels, channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(channels),
        )
        self.relu = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.relu(x + self.block(x))


class DilatedResidualBlock(nn.Module):
    """
    Dilated residual block for multi-scale feature extraction.
    Useful for capturing both fine character strokes and larger text regions.
    """

    def __init__(self, channels: int, dilation: int = 2):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(
                channels, channels, kernel_size=3, padding=dilation, dilation=dilation, bias=False
            ),
            nn.BatchNorm2d(channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(channels, channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(channels),
        )
        self.relu = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.relu(x + self.block(x))


class RNet(nn.Module):
    """
    Residual Network (R-Net) for historical document restoration.

    Input:  (B, 1, H, W) - grayscale document image normalized to [0, 1]
    Output: (B, 1, H, W) - restored document image in [0, 1]

    The network learns to:
    - Enhance faint ink strokes
    - Recover character structure from degradation
    - Suppress background noise and stains
    - Improve text/background separation
    """

    def __init__(
        self,
        in_channels: int = 1,
        out_channels: int = 1,
        base_channels: int = 64,
        num_residual_blocks: int = 8,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.in_channels = in_channels
        self.out_channels = out_channels

        # Initial feature extraction
        self.head = nn.Sequential(
            nn.Conv2d(in_channels, base_channels, kernel_size=7, padding=3, bias=False),
            nn.BatchNorm2d(base_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_channels, base_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(base_channels),
            nn.ReLU(inplace=True),
        )

        # Deep residual blocks for restoration learning
        blocks = []
        for i in range(num_residual_blocks):
            if i % 3 == 2:
                # Every 3rd block: dilated for multi-scale context
                blocks.append(DilatedResidualBlock(base_channels, dilation=2))
            else:
                blocks.append(ResidualBlock(base_channels, dropout=dropout))
        self.residual_body = nn.Sequential(*blocks)

        # Edge/stroke enhancement block
        self.edge_enhance = nn.Sequential(
            nn.Conv2d(base_channels, base_channels * 2, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(base_channels * 2),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_channels * 2, base_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(base_channels),
            nn.ReLU(inplace=True),
        )

        # Output restoration projection
        self.tail = nn.Sequential(
            nn.Conv2d(base_channels, base_channels // 2, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_channels // 2, out_channels, kernel_size=1),
            nn.Tanh(),  # Output residual correction in [-1, 1]
        )
        self.residual_scale = nn.Parameter(torch.tensor(0.4))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Extract initial features
        features = self.head(x)
        # Learn restoration through residual blocks
        residual_out = self.residual_body(features)
        # Global skip connection from head
        enhanced = self.edge_enhance(residual_out + features)
        # Project to residual delta
        delta = self.tail(enhanced)
        # Residual document restoration: input + delta, clamped to [0, 1]
        return torch.clamp(x + self.residual_scale * delta, 0.0, 1.0)


def build_rnet(checkpoint_path: Optional[str] = None, device: str = "cpu") -> RNet:
    """
    Build and optionally load an R-Net from checkpoint.

    Args:
        checkpoint_path: Path to .pt checkpoint file. If None, returns
                         an untrained model with random weights.
        device: 'cpu' or 'cuda'

    Returns:
        RNet model (eval mode if checkpoint loaded)
    """
    model = RNet(
        in_channels=1,
        out_channels=1,
        base_channels=64,
        num_residual_blocks=8,
        dropout=0.1,
    )

    if checkpoint_path:
        checkpoint = torch.load(checkpoint_path, map_location=device)
        if "model_state_dict" in checkpoint:
            model.load_state_dict(checkpoint["model_state_dict"])
        else:
            model.load_state_dict(checkpoint)
        model.eval()

    model = model.to(device)
    return model
