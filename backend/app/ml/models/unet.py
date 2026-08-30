"""
U-Net: Encoder-Decoder architecture for historical document binarization and restoration.

Architecture:
    Input
      ↓
    Encoder (contracting path) — 4 stages of downsampling
      ↓
    Bottleneck
      ↓
    Decoder (expanding path) — 4 stages of upsampling with skip connections
      ↓
    Output mask/restoration map

U-Net is particularly effective for document image processing because skip
connections preserve fine structural details (character strokes, serifs)
that would otherwise be lost during deep feature encoding. The encoder
captures global context (paper texture, illumination variation) while
skip connections recover local text detail in the decoder.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional, List


class DoubleConv(nn.Module):
    """
    Two consecutive convolution blocks with batch norm and ReLU.
    Standard building block of U-Net.
    """

    def __init__(self, in_channels: int, out_channels: int, dropout: float = 0.0):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Dropout2d(dropout) if dropout > 0 else nn.Identity(),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class Down(nn.Module):
    """Downsampling: MaxPool followed by DoubleConv."""

    def __init__(self, in_channels: int, out_channels: int):
        super().__init__()
        self.pool_conv = nn.Sequential(
            nn.MaxPool2d(2),
            DoubleConv(in_channels, out_channels),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.pool_conv(x)


class Up(nn.Module):
    """Upsampling: Bilinear upsampling + DoubleConv with skip connection."""

    def __init__(self, in_channels: int, out_channels: int):
        super().__init__()
        self.up = nn.ConvTranspose2d(in_channels, in_channels // 2, kernel_size=2, stride=2)
        self.conv = DoubleConv(in_channels, out_channels)

    def forward(self, x: torch.Tensor, skip: torch.Tensor) -> torch.Tensor:
        x = self.up(x)
        # Handle potential size mismatches from input dimensions
        if x.shape != skip.shape:
            x = F.interpolate(x, size=skip.shape[2:], mode="bilinear", align_corners=False)
        x = torch.cat([skip, x], dim=1)
        return self.conv(x)


class UNet(nn.Module):
    """
    U-Net for historical document restoration and binarization.

    Input:  (B, 1, H, W) - grayscale document image normalized to [0, 1]
    Output: (B, 1, H, W) - restored/binarized document image in [0, 1]

    The U-Net encoder compresses spatial information to understand:
    - Global illumination patterns
    - Background texture
    - Large-scale stain regions

    The decoder with skip connections recovers:
    - Fine character strokes
    - Detailed ink structure
    - Text region boundaries
    """

    def __init__(
        self,
        in_channels: int = 1,
        out_channels: int = 1,
        base_features: int = 32,
    ):
        super().__init__()
        f = base_features  # e.g., 32

        # Encoder
        self.enc1 = DoubleConv(in_channels, f)        # 1 → 32
        self.down1 = Down(f, f * 2)                    # 32 → 64
        self.down2 = Down(f * 2, f * 4)                # 64 → 128
        self.down3 = Down(f * 4, f * 8)                # 128 → 256

        # Bottleneck
        self.bottleneck = nn.Sequential(
            Down(f * 8, f * 16),                        # 256 → 512
            DoubleConv(f * 16, f * 16),                 # extra processing
        )

        # Decoder
        self.up1 = Up(f * 16, f * 8)                   # 512 → 256
        self.up2 = Up(f * 8, f * 4)                    # 256 → 128
        self.up3 = Up(f * 4, f * 2)                    # 128 → 64
        self.up4 = Up(f * 2, f)                         # 64 → 32

        # Output
        self.output_conv = nn.Sequential(
            nn.Conv2d(f, out_channels, kernel_size=1),
            nn.Tanh(),
        )
        self.residual_scale = nn.Parameter(torch.tensor(0.5))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Encoder path
        e1 = self.enc1(x)
        e2 = self.down1(e1)
        e3 = self.down2(e2)
        e4 = self.down3(e3)

        # Bottleneck
        bottleneck = self.bottleneck(e4)

        # Decoder path with skip connections
        d1 = self.up1(bottleneck, e4)
        d2 = self.up2(d1, e3)
        d3 = self.up3(d2, e2)
        d4 = self.up4(d3, e1)

        delta = self.output_conv(d4)
        return torch.clamp(x + self.residual_scale * delta, 0.0, 1.0)


def build_unet(checkpoint_path: Optional[str] = None, device: str = "cpu") -> UNet:
    """
    Build and optionally load a U-Net from checkpoint.

    Args:
        checkpoint_path: Path to .pt checkpoint file.
        device: 'cpu' or 'cuda'

    Returns:
        UNet model (eval mode if checkpoint loaded)
    """
    model = UNet(in_channels=1, out_channels=1, base_features=32)

    if checkpoint_path:
        checkpoint = torch.load(checkpoint_path, map_location=device)
        if "model_state_dict" in checkpoint:
            model.load_state_dict(checkpoint["model_state_dict"])
        else:
            model.load_state_dict(checkpoint)
        model.eval()

    model = model.to(device)
    return model
