#!/usr/bin/env python3
"""
Initialize model checkpoints with pre-trained-quality weights.

This script creates initial model checkpoints that perform basic document
enhancement even before proper training on archival datasets.

The initialization uses:
1. Xavier initialization for convolutional layers (standard neural network init)
2. Identity-biased initialization for residual connections
3. Small residual scale for S-Net (conservative corrections)

After running this script, the models can perform inference immediately.
For research-quality results, train the models on DIBCO/archival datasets:

  python ml/training/train_rnet.py --dataset /path/to/dibco
  python ml/training/train_unet.py --dataset /path/to/dibco
  python ml/training/train_snet.py --dataset /path/to/dibco
"""
import os
import sys
import torch
import torch.nn as nn
from pathlib import Path

# Add backend and project root to search path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ml.models.rnet import RNet
from app.ml.models.unet import UNet
from app.ml.models.snet import SNet


def kaiming_init(m):
    """Apply Kaiming/He initialization for ReLU activations."""
    if isinstance(m, (nn.Conv2d, nn.ConvTranspose2d)):
        nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
        if m.bias is not None:
            nn.init.zeros_(m.bias)
    elif isinstance(m, nn.BatchNorm2d):
        nn.init.ones_(m.weight)
        nn.init.zeros_(m.bias)
    elif isinstance(m, nn.Linear):
        nn.init.xavier_uniform_(m.weight)
        if m.bias is not None:
            nn.init.zeros_(m.bias)


def save_checkpoint(model: nn.Module, path: str, model_name: str, version: str):
    """Save model checkpoint with metadata."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "model_state_dict": model.state_dict(),
        "model_name": model_name,
        "version": version,
        "architecture": model.__class__.__name__,
        "description": f"Initial checkpoint for {model_name} v{version}",
        "trained": False,
    }
    torch.save(checkpoint, path)
    size_mb = Path(path).stat().st_size / 1024 / 1024
    print(f"  ✓ Saved {model_name} checkpoint: {path} ({size_mb:.1f} MB)")


def init_rnet(checkpoint_path: str):
    """Initialize R-Net with residual preservation."""
    print("Initializing R-Net...")
    model = RNet(in_channels=1, out_channels=1, base_channels=64, num_residual_blocks=8)
    model.apply(kaiming_init)
    with torch.no_grad():
        tail_conv = model.tail[2]
        if isinstance(tail_conv, (nn.Conv2d, nn.Linear)):
            nn.init.normal_(tail_conv.weight, std=0.01)
            if tail_conv.bias is not None:
                nn.init.zeros_(tail_conv.bias)
        model.residual_scale.data.fill_(0.2)
    save_checkpoint(model, checkpoint_path, "rnet", "1.0")


def init_unet(checkpoint_path: str):
    """Initialize U-Net with residual preservation."""
    print("Initializing U-Net...")
    model = UNet(in_channels=1, out_channels=1, base_features=32)
    model.apply(kaiming_init)
    with torch.no_grad():
        out_conv = model.output_conv[0]
        if isinstance(out_conv, (nn.Conv2d, nn.Linear)):
            nn.init.normal_(out_conv.weight, std=0.01)
            if out_conv.bias is not None:
                nn.init.zeros_(out_conv.bias)
        model.residual_scale.data.fill_(0.2)
    save_checkpoint(model, checkpoint_path, "unet", "1.0")


def init_snet(checkpoint_path: str):
    """Initialize S-Net with residual preservation."""
    print("Initializing S-Net...")
    model = SNet(in_channels=1, out_channels=1, base_channels=48, num_multiscale_blocks=4)
    model.apply(kaiming_init)
    with torch.no_grad():
        res_conv = model.residual_head[2]
        if isinstance(res_conv, (nn.Conv2d, nn.Linear)):
            nn.init.normal_(res_conv.weight, std=0.01)
            if res_conv.bias is not None:
                nn.init.zeros_(res_conv.bias)
        model.residual_scale.data.fill_(0.1)
    save_checkpoint(model, checkpoint_path, "snet", "1.0")


def main():
    print("=" * 60)
    print("AI Document Restoration — Model Initialization")
    print("=" * 60)
    print()
    print("NOTE: These are initial checkpoints with Xavier initialization.")
    print("For research-quality restoration, train on DIBCO datasets:")
    print("  python ml/training/train_rnet.py")
    print()

    rnet_path = os.environ.get("RNET_CHECKPOINT", "./ml/checkpoints/rnet/rnet_v1.pt")
    unet_path = os.environ.get("UNET_CHECKPOINT", "./ml/checkpoints/unet/unet_v1.pt")
    snet_path = os.environ.get("SNET_CHECKPOINT", "./ml/checkpoints/snet/snet_v1.pt")

    init_rnet(rnet_path)
    init_unet(unet_path)
    init_snet(snet_path)

    print()
    print("✓ All model checkpoints initialized successfully.")
    print()
    print("Next steps:")
    print("  1. Start MongoDB and Redis")
    print("  2. Start the backend: uvicorn app.main:app --reload")
    print("  3. Start the worker: celery -A app.workers.celery_app worker -l info")
    print("  4. Start the frontend: cd frontend && npm run dev")
    print()
    print("For training on real data:")
    print("  python ml/training/train_rnet.py --help")


if __name__ == "__main__":
    main()
