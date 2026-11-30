"""Grade a finished edit with one look LUT plus per-shot corrections, while white subtitles,
pure black and an optional logo region pass through untouched.

Why: AI-generated shots drift in exposure and contrast from take to take. One shared look
keeps the film consistent, small per-shot gain/gamma/contrast fixes match the shots to
each other, and the protect step keeps burned-in white text and a contest/brand logo
exactly as delivered (many contest guides forbid altering the logo).

Each shot is rendered separately with an input seek (frame-exact) and the parts are joined
with the concat demuxer, so the original audio is copied unchanged.

usage:
    python grade_lut.py SRC.mp4 shots.json OUT.mp4 [--logo logo_alpha.png] [--fps 24]

shots.json:
    {"cuts": [0, 68, 121, ...],                 # first frame of each shot + total frame count
     "names": ["S1", "S2", ...],                # one per shot; a shot named "END" is passed through
     "corr": {"S2": {"gain": 0.95}, "S5": {"gamma": 0.84, "gain": 1.12}}}

The logo image is any RGBA picture whose alpha marks the logo; it is scaled to the video size,
grown a little and feathered.
"""
import argparse, json, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2

N = 33  # LUT size
g = np.linspace(0, 1, N); B, G, R = np.meshgrid(g, g, g, indexing='ij'); RGB = np.stack([R, G, B], -1)


def lum(x): return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def look(x):
    """Quiet documentary look: lifted shadows (pure black stays black), gentle S, soft shoulder,
    slightly cool shadows / warm highlights, non-warm colours desaturated by 10%."""
    y = x + 0.012 * ss(0.0, 0.08, x) * (1 - x)
    l = lum(y)[..., None]
    lc = l + 0.018 * np.sin(np.clip(l, 0, 1) * np.pi * 2 - 0.9)
    lc = np.where(lc > 0.86, 0.86 + (lc - 0.86) * 0.8, lc)
    y = y * (lc / np.maximum(l, 1e-4))
    sh = np.clip(1 - l / 0.35, 0, 1); hi = np.clip((l - 0.6) / 0.4, 0, 1)
    y = y + sh * np.array([-0.006, 0.004, 0.012]) * ss(0.0, 0.05, l) + hi * np.array([0.008, 0.002, -0.006])
    mx, mn = y.max(-1, keepdims=True), y.min(-1, keepdims=True)
    warm = ((y[..., 0:1] >= y[..., 1:2]) & (y[..., 1:2] >= y[..., 2:3]) & (mx - mn > 0.04)).astype(float)
    l2 = lum(y)[..., None]; y = l2 + (y - l2) * (0.90 + 0.10 * warm)
    return np.clip(y, 0, 1)


def corr(x, gain=1.0, gamma=1.0, con=1.0, pivot=0.25):
    return np.clip(pivot + (np.clip(x, 0, 1) ** gamma * gain - pivot) * con, 0, 1)


def protect(x, y):
    """White subtitle text (bright, unsaturated) and pure black pass through unchanged."""
    sat = x.max(-1) - x.min(-1); l = lum(x)
    w = ss(0.80, 0.90, l) * (1 - ss(0.05, 0.10, sat))
    w = np.maximum(w, 1 - ss(0.0, 0.02, l))
    return y * (1 - w[..., None]) + x * w[..., None]


def write_cube(path, f):
    out = f(RGB).reshape(-1, 3)
    with open(path, 'w') as fo:
        fo.write(f'LUT_3D_SIZE {N}\n'); fo.writelines(f'{a:.6f} {b:.6f} {c:.6f}\n' for a, b, c in out)


def probe_size(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                        '-of', 'csv=p=0', path], capture_output=True, text=True, check=True)
    w, h = r.stdout.strip().split(',')[:2]; return int(w), int(h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('shots'); ap.add_argument('out')
    ap.add_argument('--logo', help='RGBA image whose alpha marks a region to keep untouched')
    ap.add_argument('--fps', type=float, default=24)
    a = ap.parse_args()
    spec = json.load(open(a.shots)); cuts, names, corrs = spec['cuts'], spec['names'], spec.get('corr', {})
    assert len(cuts) == len(names) + 1, 'cuts needs one more entry than names (the total frame count)'
    work = tempfile.mkdtemp(prefix='grade_')
    W, H = probe_size(a.src)
    mask = os.path.join(work, 'mask.png')
    if a.logo:
        alpha = cv2.imread(a.logo, cv2.IMREAD_UNCHANGED)[..., 3]
        m = cv2.resize(alpha, (W, H), interpolation=cv2.INTER_LINEAR)
        m = cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9), np.uint8)), (0, 0), 2)
    else:
        m = np.zeros((H, W), np.uint8)
    cv2.imwrite(mask, m)
    base = os.path.join(work, 'look.cube'); write_cube(base, lambda x: protect(x, look(x)))

    jobs, parts = [], []
    for i, n in enumerate(names):
        s, e = cuts[i], cuts[i + 1]; out = os.path.join(work, f'{i:03d}.mp4'); parts.append(out)
        if n == 'END':
            vf = '[0:v]scale=in_color_matrix=bt709:in_range=tv,format=gbrp[v]'
        else:
            lut = base
            if n in corrs:
                lut = os.path.join(work, f'{n}.cube')
                write_cube(lut, lambda x, c=corrs[n]: protect(x, look(corr(x, **c))))
            # explicit bt709 in and out: without it the yuv<->rgb step shifts colours (a logo turned orange)
            vf = (f"[0:v]scale=in_color_matrix=bt709:in_range=tv,format=gbrp,split[o][s];"
                  f"[s]lut3d=file={lut}:interp=tetrahedral[g];[1:v]format=gbrp[m];[g][o][m]maskedmerge[v]")
        jobs.append(['ffmpeg', '-v', 'error', '-y', '-ss', f'{s / a.fps:.6f}', '-i', a.src,
                     '-loop', '1', '-framerate', str(a.fps), '-i', mask,
                     '-filter_complex', vf + ';[v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[vo]',
                     '-map', '[vo]', '-frames:v', str(e - s), '-an', '-c:v', 'libx264', '-preset', 'medium',
                     '-threads', '2', '-crf', '13', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                     '-color_trc', 'bt709', '-color_range', 'tv', out])
    # one job at a time: parallel 4K jobs ran out of memory
    with ThreadPoolExecutor(1) as ex:
        list(ex.map(lambda c: subprocess.run(c, check=True), jobs))
    lst = os.path.join(work, 'list.txt')
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', a.src,
                    '-map', '0:v', '-map', '1:a?', '-c', 'copy', '-movflags', '+faststart', a.out], check=True)
    print('written', a.out)


if __name__ == '__main__':
    main()
