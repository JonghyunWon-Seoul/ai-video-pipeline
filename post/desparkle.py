"""Remove small LED-like sparkles that a video model added to an object (e.g. glowing knots on a cloth bundle).

Usage (as a module, per frame):
    core = core_mask(frame_bgr)      # steady it over +-2 frames before use
    fixed = clean(frame_bgr, core)

1. Find small bright points with a morphological top-hat (works even when the point sits on lit fabric),
   keep only warm ones, and steady the mask over +-2 frames so it doesn't flicker.
2. Inpaint the points, then put the fabric's fine grain back.
3. Pull down the warm bloom around them (highlight compression + less warm chroma) so the knot
   no longer looks lit from inside.
"""
import cv2, numpy as np

SE_TOP = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))

def lum_of(f):
    return 0.299 * f[..., 2] + 0.587 * f[..., 1] + 0.114 * f[..., 0]

def core_mask(im, lum_min=150, max_area=6000, max_wh=170):
    f = im.astype(np.float32)
    lum = lum_of(f)
    top = cv2.morphologyEx(lum, cv2.MORPH_TOPHAT, SE_TOP)
    warm = cv2.GaussianBlur(f[..., 2] - f[..., 0], (0, 0), 10)
    cand = ((top > 38) & (lum > lum_min) & (warm > 12)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cand, 8)
    keep = np.zeros_like(cand)
    for i in range(1, n):
        if st[i, 4] <= max_area and st[i, 2] < max_wh and st[i, 3] < max_wh:
            keep[lab == i] = 1
    return keep

def ell(d):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))

def clean(im, core, hole_d=23, zone_d=121, thr=95.0, keep=0.3):
    if core.sum() == 0:
        return im
    f = im.astype(np.float32)
    hole = cv2.dilate(core * 255, ell(hole_d))
    base = cv2.inpaint(im, hole, 6, cv2.INPAINT_TELEA).astype(np.float32)
    grain = f - cv2.GaussianBlur(f, (0, 0), 1.5)
    a = np.clip(cv2.GaussianBlur(hole.astype(np.float32) / 255, (0, 0), 4) * 1.5, 0, 1)[..., None]
    out = f * (1 - a) + (base + grain * 0.5) * a
    # bloom: compress highlights and cool them a little around the points
    zone = cv2.GaussianBlur(cv2.dilate(core * 255, ell(zone_d)).astype(np.float32) / 255, (0, 0), 20)[..., None]
    L = lum_of(out)[..., None]
    Lc = np.where(L > thr, thr + (L - thr) * keep, L)
    scaled = out * (Lc / np.maximum(L, 1))
    gray = lum_of(scaled)[..., None]
    scaled = gray + (scaled - gray) * 0.5
    out = out * (1 - zone) + scaled * zone
    return np.clip(out, 0, 255).astype(np.uint8)
