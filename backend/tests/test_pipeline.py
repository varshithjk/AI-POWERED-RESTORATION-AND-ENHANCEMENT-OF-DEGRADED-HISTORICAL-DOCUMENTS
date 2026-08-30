import unittest
import numpy as np
import torch

from app.ml.inference import run_inference, get_device, get_device_name, set_pipeline_seed
from app.ml.clarity import enhance_restoration_clarity
from app.preprocessing.pipeline import convert_to_grayscale, enhance_contrast_clahe


class TestRestorationPipeline(unittest.TestCase):
    def setUp(self):
        set_pipeline_seed(42)
        # 800x600 test image with simulated degraded text
        self.test_image = np.full((800, 600), 220, dtype=np.uint8)
        # Add simulated dark text strokes
        self.test_image[100:120, 100:500] = 50
        self.test_image[200:220, 100:500] = 40
        self.test_image[300:320, 100:500] = 60

    def test_device_detection(self):
        device = get_device()
        device_name = get_device_name()
        self.assertIsNotNone(device)
        self.assertIsNotNone(device_name)
        print(f"\n[PASS] Detected device: {device_name} ({device})")

    def test_rnet_inference_and_determinism(self):
        # Run 1
        res1, dev1, t1 = run_inference(
            self.test_image,
            model_name="rnet",
            tile_size=512,
            overlap=64,
            batch_size=4,
            seed=42,
        )
        self.assertEqual(res1.shape, self.test_image.shape)
        self.assertGreater(t1, 0.0)

        # Run 2 with same seed must be 100% numerically identical
        res2, dev2, t2 = run_inference(
            self.test_image,
            model_name="rnet",
            tile_size=512,
            overlap=64,
            batch_size=4,
            seed=42,
        )
        self.assertTrue(np.array_equal(res1, res2), "Outputs must be identical for identical seed")
        print(f"\n[PASS] R-Net batched inference: {t1:.2f}s, Deterministic: True")

    def test_unet_inference(self):
        res, dev, t = run_inference(
            self.test_image,
            model_name="unet",
            tile_size=512,
            overlap=64,
            batch_size=4,
            seed=42,
        )
        self.assertEqual(res.shape, self.test_image.shape)
        print(f"\n[PASS] U-Net batched inference: {t:.2f}s")

    def test_snet_inference(self):
        res, dev, t = run_inference(
            self.test_image,
            model_name="snet",
            tile_size=512,
            overlap=64,
            batch_size=4,
            seed=42,
        )
        self.assertEqual(res.shape, self.test_image.shape)
        print(f"\n[PASS] S-Net batched inference: {t:.2f}s")

    def test_clarity_enhancement(self):
        enhanced = enhance_restoration_clarity(
            self.test_image,
            sharpness_strength=1.2,
            contrast_boost=1.15,
            preserve_dimensions=True,
        )
        self.assertEqual(enhanced.shape, self.test_image.shape)
        print(f"\n[PASS] Clarity enhancement verified (dimensions preserved: {enhanced.shape})")


if __name__ == "__main__":
    unittest.main()
