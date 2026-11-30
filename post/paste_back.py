"""Paste an image-model edit of a crop back into the original frame, changing only what the edit changed.

Workflow: crop the problem area from a frame, fix it in an image model (e.g. Nano Banana),
then paste it back. Faces and everything outside the fix keep the original pixels.
The script finds the bright, warm problem area in the original crop (lights, glow),
keeps only the pixels the edit actually changed inside it, matches the edit's colour to a
ring of surrounding original pixels, and puts the original film grain back on top.

usage:
    python paste_back.py ORIGINAL_FRAME.jpg EDITED_CROP.png OUT.jpg X Y W H
    (X Y W H = the crop box that was sent to the image model, in original-frame pixels)
"""
import sys
import cv2, numpy as np

orig_p, nb_p, out_p = sys.argv[1:4]
x, y, w, h = map(int, sys.argv[4:8])
full = cv2.imread(orig_p)
orig = full[y:y + h, x:x + w].astype(np.float32)

nb = cv2.imread(nb_p)
# bring the edit to the crop's exact aspect and size (centre-crop if the aspect drifted)
nh, nw = nb.shape[:2]
if abs(nw / nh - w / h) > 0.01:
    if nw / nh > w / h:
        cw = int(nh * w / h); nb = nb[:, (nw - cw) // 2:(nw - cw) // 2 + cw]
    else:
        ch = int(nw * h / w); nb = nb[(nh - ch) // 2:(nh - ch) // 2 + ch]
nb = cv2.resize(nb, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)

# where the lights and their glow were: bright, warm pixels in the original crop, grown generously
lum = 0.299 * orig[..., 2] + 0.587 * orig[..., 1] + 0.114 * orig[..., 0]
warm = orig[..., 2] - orig[..., 0]
seed = ((lum > 150) & (warm > 20)).astype(np.uint8) * 255
zone = cv2.dilate(seed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (71, 71)))

# what the edit actually changed inside that zone
diff = cv2.GaussianBlur(np.abs(nb - orig).mean(2), (0, 0), 3)
changed = ((diff > 10) & (zone > 0)).astype(np.uint8) * 255
mask = cv2.dilate(changed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
a = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 6)[..., None]

# match the edit's colour to the original in a ring around the mask (the edit can drift in tone)
ring = (cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) > 0) & (mask == 0)
if ring.sum() > 200:
    for c in range(3):
        nb[..., c] += orig[..., c][ring].mean() - nb[..., c][ring].mean()

# give the pasted pixels the same grain as the original
grain = orig - cv2.GaussianBlur(orig, (0, 0), 1.2)
nb_s = cv2.GaussianBlur(nb, (0, 0), 1.2) + grain

res = orig * (1 - a) + nb_s * a
full = full.copy()
full[y:y + h, x:x + w] = np.clip(res, 0, 255).astype(np.uint8)
cv2.imwrite(out_p, full, [cv2.IMWRITE_JPEG_QUALITY, 95])
print('written', out_p, 'replaced px', int((a[..., 0] > 0.5).sum()))
