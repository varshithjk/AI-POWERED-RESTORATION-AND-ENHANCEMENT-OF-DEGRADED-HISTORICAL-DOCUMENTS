"""
S-Net: Stroke/Edge Refinement Network for post-restoration enhancement.

This network operates AFTER R-Net or U-Net to refine the restored document by:
1. Edge sharpening — strengthen character boundaries that were blurred
2. Stroke width correction — normalize uneven ink strokes
3. Artifact suppression — remove halos, ringing, and blending artifacts
4. Background cleanup — suppress residual background noise
5. Contrast finalization — ensure clean text/background separation

Architecture:
- Shallow but wide convolutional network
- Multi-scale feature aggregation using parallel dilated convolutions (ASPP-style)
- Residual learning: SNet learns the RESIDUAL correction, not the full image
- Channel attention for adaptive feature weighting

This is the project's S-Net implementation. The architecture is designed
specifically for the refinement task following initial restoration.
Do not claim research benchmark performance without training and evaluation.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional


class ChannelAttention(nn.Module):
    """
    Squeeze-and-Excitation channel attention.
    Allows the network to focus on the most informative channels.
    """

    def __init__(self, channels: int, reduction: int = 4):
        super().__init__()
        self.squeeze = nn.AdaptiveAvgPool2d(1)
        self.excite = nn.Sequential(
            nn.Flatten(),
            nn.Linear(channels, channels // reduction),
            nn.ReLU(inplace=True),
            nn.Linear(channels // reduction, channels),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        w = self.squeeze(x)
        w = self.excite(w).view(x.shape[0], x.shape[1], 1, 1)
        return x * w


class MultiScaleBlock(nn.Module):
    """
    Parallel dilated convolutions at multiple scales for multi-scale refinement.
    Captures both fine stroke details (dilation=1) and larger structure (dilation=4).
    """

    def __init__(self, channels: int):
        super().__init__()
        mid = channels // 4

        self.branch1 = nn.Conv2d(channels, mid, kernel_size=1)  # 1×1
        self.branch3 = nn.Sequential(
            nn.Conv2d(channels, mid, kernel_size=1),
            nn.Conv2d(mid, mid, kernel_size=3, padding=1, dilation=1),
        )
        self.branch5 = nn.Sequential(
            nn.Conv2d(channels, mid, kernel_size=1),
            nn.Conv2d(mid, mid, kernel_size=3, padding=2, dilation=2),
        )
        self.branch7 = nn.Sequential(
            nn.Conv2d(channels, mid, kernel_size=1),
            nn.Conv2d(mid, mid, kernel_size=3, padding=4, dilation=4),
        )
        self.fuse = nn.Sequential(
            nn.Conv2d(mid * 4, channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(channels),
            nn.ReLU(inplace=True),
        )
        self.attention = ChannelAttention(channels)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b1 = self.branch1(x)
        b3 = self.branch3(x)
        b5 = self.branch5(x)
        b7 = self.branch7(x)
        fused = self.fuse(torch.cat([b1, b3, b5, b7], dim=1))
        attended = self.attention(fused)
        return attended + x  # Residual


class SNet(nn.Module):
    """
    Stroke/Edge Refinement Network (S-Net).

    Input:  (B, 1, H, W) - initially restored document image in [0, 1]
    Output: (B, 1, H, W) - refined document image in [0, 1]

    S-Net learns the RESIDUAL correction:
        refined = clamp(restored + residual_correction)

    This allows the network to make targeted, subtle improvements
    without risking catastrophic changes to the overall restoration quality.
    """

    def __init__(
        self,
        in_channels: int = 1,
        out_channels: int = 1,
        base_channels: int = 48,
        num_multiscale_blocks: int = 4,
    ):
        super().__init__()

        # Input feature embedding
        self.input_embed = nn.Sequential(
            nn.Conv2d(in_channels, base_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(base_channels),
            nn.ReLU(inplace=True),
        )

        # Multi-scale refinement blocks
        self.refinement_blocks = nn.Sequential(
            *[MultiScaleBlock(base_channels) for _ in range(num_multiscale_blocks)]
        )

        # Edge enhancement module
        self.edge_enhance = nn.Sequential(
            # Learned Laplacian-style edge detection
            nn.Conv2d(base_channels, base_channels, kernel_size=3, padding=1, groups=base_channels),
            nn.Conv2d(base_channels, base_channels // 2, kernel_size=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_channels // 2, base_channels, kernel_size=1),
        )

        # Residual correction output (NOT a full image — just the delta)
        self.residual_head = nn.Sequential(
            nn.Conv2d(base_channels, base_channels // 2, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_channels // 2, out_channels, kernel_size=1),
            nn.Tanh(),  # Output in [-1, 1] — this is a correction delta
        )

        # Scale factor for residual (prevent over-correction)
        self.residual_scale = nn.Parameter(torch.tensor(0.1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Embed features
        features = self.input_embed(x)
        # Apply multi-scale refinement
        refined = self.refinement_blocks(features)
        # Edge enhancement
        edge_features = self.edge_enhance(refined) + refined
        # Compute residual correction
        residual = self.residual_head(edge_features)
        # Apply scaled residual correction and clamp to [0, 1]
        output = torch.clamp(x + self.residual_scale * residual, 0.0, 1.0)
        return output


def build_snet(checkpoint_path: Optional[str] = None, device: str = "cpu") -> SNet:
    """
    Build and optionally load an S-Net from checkpoint.

    Args:
        checkpoint_path: Path to .pt checkpoint file.
        device: 'cpu' or 'cuda'

    Returns:
        SNet model (eval mode if checkpoint loaded)
    """
    model = SNet(
        in_channels=1,
        out_channels=1,
        base_channels=48,
        num_multiscale_blocks=4,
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
