"""Cinematic post-processing for Cycles renders: bloom, wet-night grade, vignette, fine grain.
Usage: python postprocess.py input.png output.png [--strength 1.0]
"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter


def bloom_layer(arr, threshold=0.72, radii=(7, 22, 55), weights=(0.50, 0.35, 0.28)):
    lum = arr.max(axis=2)
    mask = np.clip((lum - threshold) / (1.0 - threshold), 0, 1) ** 1.3
    hi = arr * mask[..., None]
    out = np.zeros_like(arr)
    for r, w in zip(radii, weights):
        pil = Image.fromarray(np.clip(hi * 255, 0, 255).astype(np.uint8))
        # downscale for large radii for speed and softer glow
        if r > 15:
            small = pil.resize((max(1, pil.width // 4), max(1, pil.height // 4)), Image.BILINEAR)
            small = small.filter(ImageFilter.GaussianBlur(r / 4.0))
            blur = np.asarray(small.resize(pil.size, Image.BICUBIC), dtype=np.float32) / 255.0
        else:
            blur = np.asarray(pil.filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0
        out += blur * w
    return out


def grade(path_in, path_out, strength=1.0, grain=0.006, vig=0.86, sat=1.07, contrast=1.06, bloom_thr=0.70):
    im = Image.open(path_in).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    # --- bloom (screen blend)
    bl = bloom_layer(arr, threshold=bloom_thr)
    arr = 1.0 - (1.0 - arr) * (1.0 - np.clip(bl * 0.75 * strength, 0, 1))
    # --- contrast around 0.42 (protect highlights)
    arr = np.clip(arr, 0, 1)
    arr = np.clip((arr - 0.42) * contrast + 0.42, 0, 1)
    # --- saturation
    lum = (arr * np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).sum(axis=2, keepdims=True)
    arr = np.clip(lum + (arr - lum) * sat, 0, 1)
    # --- split tone: cool shadows, warm highlights
    lum = (arr * np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).sum(axis=2, keepdims=True)
    shadow = (1.0 - lum) ** 2.2
    high = lum ** 2.0
    arr = arr + shadow * np.array([-0.010, 0.002, 0.024], dtype=np.float32) * strength
    arr = arr + high * np.array([0.018, 0.006, -0.012], dtype=np.float32) * strength
    # --- gentle S-curve (filmic toe)
    arr = np.clip(arr, 0, 1)
    arr = arr * arr * (3 - 2 * arr) * 0.35 + arr * 0.65
    # --- vignette
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / (w - 1) - 0.5) * 2; ny = (yy / (h - 1) - 0.5) * 2
    r = np.sqrt(nx * nx + ny * ny) / 1.4142
    v = 1.0 - (1.0 - vig) * (r ** 2.2) * strength
    arr = arr * v[..., None]
    # --- fine film grain
    rng = np.random.default_rng(20261217)
    n = rng.normal(0, grain, (h, w, 1)).astype(np.float32) * (0.5 + 0.5 * (1.0 - lum))
    arr = np.clip(arr + n, 0, 1)
    out = Image.fromarray((arr * 255 + 0.5).astype(np.uint8))
    out.save(path_out)
    return out


if __name__ == "__main__":
    inp = sys.argv[1]; outp = sys.argv[2]
    strength = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    grade(inp, outp, strength=strength)
    print("graded", outp)
