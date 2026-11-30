"""Re-grade a location still so its color matches the character reference stills
(used before sending stills to an image-to-video model, so every reference shares one color cast).

Keeps the image's own light and shadow (L channel, with an optional small lift)
and transfers only the color cast (a/b channels mean and spread in Lab) from a
target image. Usage: grade_match.py SRC TARGET OUT [lift] [chroma]
"""
import sys
import numpy as np
import cv2

src_p, tgt_p, out_p = sys.argv[1:4]
lift = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0      # >1 brightens midtones a little
chroma = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0    # scales the transferred color spread

src = cv2.imread(src_p, cv2.IMREAD_COLOR)
tgt = cv2.imread(tgt_p, cv2.IMREAD_COLOR)
s = cv2.cvtColor(src, cv2.COLOR_BGR2LAB).astype(np.float32)
t = cv2.cvtColor(tgt, cv2.COLOR_BGR2LAB).astype(np.float32)

out = s.copy()
for c in (1, 2):
    sm, ss = s[..., c].mean(), s[..., c].std() + 1e-6
    tm, ts = t[..., c].mean(), t[..., c].std()
    out[..., c] = (s[..., c] - sm) / ss * ts * chroma + tm

# gentle midtone lift without clipping highlights
L = out[..., 0] / 255.0
L = np.power(L, 1.0 / lift)
out[..., 0] = L * 255.0

res = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
cv2.imwrite(out_p, res, [cv2.IMWRITE_JPEG_QUALITY, 93])
print('written', out_p, res.shape)
