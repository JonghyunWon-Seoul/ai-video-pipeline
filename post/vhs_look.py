"""1990s VHS camcorder look for 1080p footage, plus tape-damage transitions.

The picture is cropped to 4:3 (1440x1080) and placed back in a 16:9 frame. The look works in
YCrCb like a real VHS deck: soft luma with horizontal edge-enhance ringing, low-resolution
chroma smeared to the right, slow line jitter, head-switching noise at the bottom and a
rare tracking line. `damage()` makes cuts that feel like a real tape problem (hold slip,
roll bar, chroma shift, snow, black frames) instead of a noise overlay.

usage:
    python vhs_look.py IN_1080p.mp4 OUT.mp4
"""
import subprocess, sys
import numpy as np, cv2

W, H = 1920, 1080; CW = 1440; CX = (W - CW) // 2; FPS = 24
rng = np.random.default_rng(11)


def reader(path):
    # passthrough: some generated mp4s carry a wrong frame-rate in their metadata
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-fps_mode', 'passthrough', '-f', 'rawvideo',
                          '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    p.wait()


class Writer:
    def __init__(self, path):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '14',
                                   '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
        self.n = 0

    def put(self, img):
        self.p.stdin.write(np.ascontiguousarray(np.clip(img, 0, 255).astype(np.uint8)).tobytes()); self.n += 1

    def close(self):
        self.p.stdin.close(); self.p.wait()


def lowfreq(h, w, sh, sw, sigma):
    return cv2.resize(rng.normal(0, sigma, (sh, sw)).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)


_xx = None
def shift_rows(img, off):
    global _xx
    h, w = img.shape[:2]
    if _xx is None or _xx.shape != (h, w): _xx = np.tile(np.arange(w, dtype=np.float32), (h, 1))
    mx = _xx + off[:, None].astype(np.float32); my = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1)
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


class Look:
    """Persistent VHS look state (slowly varying jitter). Call with an RGB uint8 1080p frame,
    returns the 4:3 picture as float RGB 0-1."""
    def __init__(self):
        self.t = 0; self.jit = np.zeros(H, np.float32)

    def __call__(self, rgb8):
        self.t += 1
        im = rgb8[:, CX:CX + CW].astype(np.float32) / 255.0
        ycc = cv2.cvtColor(im, cv2.COLOR_RGB2YCrCb)
        Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
        # luma: soft + horizontal edge-enhance ringing
        Y = cv2.resize(cv2.resize(Y, (620, 540), interpolation=cv2.INTER_AREA), (CW, H), interpolation=cv2.INTER_CUBIC)
        Y = Y + 0.55 * (Y - cv2.GaussianBlur(Y, (0, 0), sigmaX=3.5, sigmaY=0.3))
        Y = 0.055 + 0.88 * Y
        Y = Y + lowfreq(H, CW, 540, 300, 0.022) + rng.normal(0, 0.012, (H, CW)).astype(np.float32)

        # chroma: smeared, shifted right, desaturated, slightly warm
        def ch(c, bias):
            c = cv2.resize(cv2.resize(c, (110, 540), interpolation=cv2.INTER_AREA), (CW, H), interpolation=cv2.INTER_LINEAR)
            c = np.roll(c, 9, axis=1)
            return 0.5 + (c - 0.5) * 0.78 + bias + lowfreq(H, CW, 60, 20, 0.008)
        Cr = ch(Cr, 0.008); Cb = ch(Cb, -0.012)
        out = cv2.cvtColor(np.dstack([Y, Cr, Cb]).astype(np.float32), cv2.COLOR_YCrCb2RGB)
        # line jitter
        self.jit = 0.8 * self.jit + 0.2 * rng.normal(0, 0.9, H).astype(np.float32)
        out = shift_rows(out, np.convolve(self.jit, np.ones(3) / 3, 'same'))
        # head switching at the bottom
        hs = int(12 + rng.integers(0, 7))
        off = np.linspace(0, 1, hs) ** 1.5 * rng.uniform(25, 45)
        out[-hs:] = shift_rows(out[-hs:], off)
        out[-hs:] = out[-hs:] * 0.65 + rng.random((hs, CW, 1)).astype(np.float32) * 0.35
        # rare tracking line
        if rng.random() < 0.035: band(out, rng.integers(0, H), rng.integers(3, 10), 0.5)
        return np.clip(out, 0, 1)


def place(out43):
    """Put the 4:3 picture back in a black 16:9 frame."""
    full = np.zeros((H, W, 3), np.float32); full[:, CX:CX + CW] = out43; return full


# ---------- transition damage (works on a float image of any width) ----------
def snowimg(h, w):
    n = cv2.resize(rng.random((max(1, h // 2), max(1, w // 4))).astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST)
    return np.repeat((n * 0.7 + rng.random((h, w)).astype(np.float32) * 0.3)[..., None], 3, 2)


def band(img, y, h, s):
    h = int(h); y = int(y); y0 = max(0, y); y1 = min(img.shape[0], y + h)
    if y1 <= y0: return
    w = img.shape[1]; seg = img[y0:y1]
    seg = shift_rows(seg, rng.uniform(-220, 220) * np.ones(y1 - y0) * s)
    n = snowimg(y1 - y0, w)
    streak = (rng.random((y1 - y0, w, 1)) > 0.7).astype(np.float32) * rng.random((y1 - y0, 1, 1))
    img[y0:y1] = np.clip(seg * (1 - 0.7 * s) + n * 0.7 * s + streak * 0.5 * s, 0, 1)


def damage(img, s=0, k=0, snow=0, roll=0, tear=0, chroma=0, black=False):
    """s: band strength, k: number of bands, snow: 0-1, roll: rows of vertical roll,
    tear: horizontal hold slip amount, chroma: pixel shift of red/blue, black: a black frame."""
    if black: return np.zeros_like(img)
    h, w = img.shape[:2]; img = img.copy()
    if chroma:
        b = img[..., 2].copy(); r = img[..., 0].copy()
        img[..., 0] = np.roll(r, int(chroma), 1); img[..., 2] = np.roll(b, -int(chroma), 1)
    if tear:  # horizontal hold slip: the top of the frame skews
        y = np.arange(h, dtype=np.float32); off = tear * (1 - y / h) ** 2 * rng.uniform(150, 300) + np.sin(y / 37) * tear * 12
        img = shift_rows(img, off)
    if roll:
        img = np.roll(img, int(roll), 0); bar = int(roll) % h
        img[max(0, bar - 30):bar + 10] = 0; img[bar + 10:bar + 14] = 0.85
    for _ in range(k): band(img, rng.integers(0, h), rng.integers(6, 60), s)
    if snow: img = img * (1 - snow) + snowimg(h, w) * snow
    return np.clip(img, 0, 1)


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    look, w = Look(), Writer(dst)
    for fr in reader(src):
        w.put(place(look(fr)) * 255)
    w.close(); print('frames', w.n)
