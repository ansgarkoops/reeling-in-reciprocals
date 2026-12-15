# version 13
# Reeling in reciprocals: N/((N-1)/(.../(2/1))) = N!!/(N-1)!!, drawn as one fraction bar
# that keeps turning and reels in the next number with every half-turn.
# Usage: python3 reeling_in_reciprocals.py [output.gif]
import math, cairocffi as cairo, numpy as np
from PIL import Image

S = 48            # font size in px (1 em)
FPS = 25
FONT = "Latin Modern Roman"
LINE = 0.045 * S  # stroke width of bar, slashes and crosses
N = 6            # largest number: N/((N-1)/(.../(2/1)))
COLOR = True      # colour the numbers by where they end up (top / bottom)
TOPC = (0, 0, 0)                                      # black: N, N-2, ...
BOTC = (0.80, 0.08, 0.08) if COLOR else (0, 0, 0)   # red: N-1, N-3, ...
def colour_of(ch):
    if not ch.isdigit(): return (0, 0, 0)
    return TOPC if int(ch) % 2 == N % 2 else BOTC

# ---------- measuring ----------
_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10)
_ctx = cairo.Context(_surf)
_ctx.select_font_face(FONT); _ctx.set_font_size(S)
def adv(ch): return _ctx.text_extents(ch)[4]
def ext(ch): return _ctx.text_extents(ch)

SLASH_W = 0.50 * S
TIMES_W = 0.78 * S
def width(tok):
    k = tok[0]
    if k == 's': return SLASH_W        # slash (may morph into x)
    if k == 'x': return TIMES_W
    if k == 'd': return adv(tok[1])
    if k == 'p': return adv('(')
    if k == 'q': return adv(')')
    raise ValueError(tok)

def row_layout(tokens, x_left):
    """centre x of each token in a horizontal row starting at x_left"""
    out, x = {}, x_left
    for t in tokens:
        w = width(t); out[t] = x + w / 2; x += w
    return out, x - x_left

def row_offsets(tokens):
    pos, w = row_layout(tokens, 0)
    return {t: p - w / 2 for t, p in pos.items()}, w

# ---------- stages ----------
# block rows; 's3' etc. inside a block are drawn as x (morph finished)
def row_of(nums):
    r = []
    for m in nums: r += ['d%d' % m, 's%d' % m]
    return r[:-1]
def inline_pre(k):  # tokens d_N s_N p_(N-1) ... down to number k (inclusive), with its slash
    r = []
    for m in range(N, k - 1, -1):
        if m < N: r.append('p%d' % m)
        r += ['d%d' % m, 's%d' % m]
    return r
P = inline_pre(3) + ['p2']
Q = ['q%d' % m for m in range(2, N)]
stages = [dict(pre=P + ['d2'], post=['d1'] + Q, top=['d2'], bot=['d1'])]   # inline
for j in range(1, N):
    top_n = list(range(j + 1, 0, -2)); bot_n = list(range(j, 0, -2))
    top, bot = row_of(top_n), row_of(bot_n)
    if 2 <= j and j + 1 <= N - 1: top = ['p%d' % (j + 1)] + top + ['q%d' % (j + 1)]
    pre = inline_pre(j + 2) if j + 2 <= N else []
    post = ['q%d' % m for m in range(j + 2, N)]
    stages.append(dict(pre=pre, post=post, top=top, bot=bot))
PHI = [65] + [-180 * j for j in range(N - 1)]          # bar direction (degrees)
B_ROW = 0.62 * S                          # row centre distance from axis
GAP = 0.08 * S                            # bar overhang
XR = 0.0                                  # right edge of left-hand side

def tw(tokens):
    # widths inside a block use x width for s-tokens
    return sum(TIMES_W if t[0] == 's' else width(t) for t in tokens)

for i, st in enumerate(stages):
    if i == 0:
        toks = P + ['d2', 's2', 'd1'] + Q
        pos, w = row_layout(toks, XR - sum(width(t) for t in toks))
        st['pos'] = pos; st['C'] = pos['s2']
        st['off'] = {'d2': 0.0, 'd1': 0.0}
        st['A'] = 0.18 * S / math.cos(math.radians(65))
        st['Bv'] = 0.50 * S / math.sin(math.radians(65))
        st['a'] = (pos['s2'] - pos['d2']) / math.sin(math.radians(65))
        st['pre'] = P[:]; st['post'] = Q[:]
        st['rw'] = {'+': adv('2'), '-': adv('1')}
        st['b'] = 0.0
        continue
    def rw(r):
        x, o = 0, {}
        ws = [TIMES_W if t[0] == 's' else width(t) for t in r]
        tot = sum(ws)
        for t, w_ in zip(r, ws):
            o[t] = x + w_ / 2 - tot / 2; x += w_
        return o, tot
    ot, wt = rw(st['top']); ob, wb = rw(st['bot'])
    bw = max(wt, wb) + 2 * GAP + 0.1 * S
    post_w = sum(width(t) for t in st['post'])
    pre_w = sum(width(t) for t in st['pre'])
    x0 = XR - post_w - bw - pre_w
    pos, _ = row_layout(st['pre'], x0)
    C = x0 + pre_w + bw / 2
    pos2, _ = row_layout(st['post'], C + bw / 2)
    pos.update(pos2)
    st['pos'] = pos; st['C'] = C
    st['off'] = {**ot, **ob}
    st['A'] = max(wt, wb) / 2 + GAP
    st['Bv'] = 0.55 * S
    st['a'] = max(wt, wb) / 2 + 0.25 * S
    st['b'] = B_ROW
    st['rwt'], st['rwb'] = wt, wb

AXIS = 0.0  # y of math axis (screen coords, y down)

def smooth(u, a=0.0, b=1.0):
    if u <= a: return 0.0
    if u >= b: return 1.0
    x = (u - a) / (b - a); return x * x * (3 - 2 * x)

def hermite(u, m0, m1):
    return (u**3 - 2*u**2 + u) * m0 + (-2*u**3 + 3*u**2) + (u**3 - u**2) * m1

# segment timing; matched angular speed when the bar is horizontal
W_H = 30.0  # deg/s at horizontal
SEG_T = [1.4] + [2.0] * (N - 2)
HOLD0, HOLD1 = 1.4, 3.0
def seg_slopes(i):
    d = abs(PHI[i + 1] - PHI[i]); T = SEG_T[i]
    m = W_H * T / d
    m0 = 0.0 if i == 0 else m
    m1 = 0.0 if i == N - 2 else m
    return m0, m1

# membership: G+ (on +normal side) always holds d2; G- holds d1
def group_of(tok, i_end):
    st = stages[i_end]
    # at stage i_end, the normal points up if phi = 0 mod 360, else down
    up = (PHI[i_end] % 360) == 0
    in_top = tok in st['top']
    return '+' if in_top == up else '-'

ABSORB = {}
for i in range(1, N - 1):
    k = i + 2
    ABSORB[i] = (['p%d' % k] if k < N else []) + ['d%d' % k, 's%d' % k] + (['q%d' % k] if k < N else [])
REMOVE = {0: ['p2', 'q2']}

def lerp(a, b, t): return a + (b - a) * t

def group_widths(i):
    st = stages[i]
    if i == 0: return st['rw']
    up = (PHI[i] % 360) == 0
    return {'+': st['rwt'] if up else st['rwb'], '-': st['rwb'] if up else st['rwt']}

PAD = 0.06 * S
GEO = []     # raw layout per frame (first pass)
def frame_state(i, u, fix=None):
    """draw items for segment i (stage i -> i+1) at progress u in [0,1];
    fix = (C, edge): planned block centre and right edge of the waiting numbers"""
    s0, s1 = stages[i], stages[i + 1]
    m0, m1 = seg_slopes(i)
    g = hermite(u, m0, m1)
    phi = math.radians(lerp(PHI[i], PHI[i + 1], g))
    s = smooth(u)
    A = lerp(s0['A'], s1['A'], s); Bv = lerp(s0['Bv'], s1['Bv'], s)
    a = lerp(s0['a'], s1['a'], s)
    b = lerp(s0['b'], s1['b'], smooth(u, 0, 0.8) if i == 0 else s)
    w = smooth(u, 0.15, 0.72)           # reel-in progress of absorbed tokens
    fade = smooth(u, 0, 0.35)            # parentheses disappearing
    absorbed = ABSORB.get(i, []); removed = REMOVE.get(i, [])
    w0, w1 = group_widths(i), group_widths(i + 1)
    gw = {G: lerp(w0[G], w1[G], s) for G in '+-'}
    # block geometry relative to its centre C (C set below)
    dx, dy = A * math.cos(phi), -Bv * math.sin(phi)
    nx, ny = math.cos(phi + math.pi / 2), -math.sin(phi + math.pi / 2)
    grel = {'+': (a * nx, b * ny), '-': (-a * nx, -b * ny)}
    L = min(-abs(dx), grel['+'][0] - gw['+'] / 2, grel['-'][0] - gw['-'] / 2) - PAD
    R = max(abs(dx), grel['+'][0] + gw['+'] / 2, grel['-'][0] + gw['-'] / 2) + PAD
    if i == 0:  # inline start: slash spacing exactly as in the text
        L = lerp(-(SLASH_W / 2 + adv('2')), L, s); R = lerp(SLASH_W / 2 + adv('1'), R, s)
    def wt(t):  # closing bracket hooks onto the denominator first, then rides along
        return smooth(u, 0.0, 0.35) if t[0] == 'q' else w
    def fac(t):
        if t in absorbed: return 1 - wt(t)
        if t in removed: return 1 - fade
        return 1.0
    post_w = sum(width(t) * fac(t) for t in s0['post'])
    C = XR - post_w - R
    edge = C + L
    pre_w = sum(width(t) * fac(t) for t in s0['pre'])
    Z = XR
    if fix is None:
        GEO.append((C, L, pre_w, R, post_w, i, u))
    else:
        C, edge, Z = fix
    x = Z - post_w; inline = {}
    for t in s0['post']:
        ww = width(t) * fac(t); inline[t] = x + ww / 2; x += ww
    x = edge
    for t in reversed(s0['pre']):
        ww = width(t) * fac(t); inline[t] = x - ww / 2; x -= ww
    items = [('rhs', Z), ('line', C - dx, AXIS - dy, C + dx, AXIS + dy, 1.0)]
    for t in s1['top'] + s1['bot']:
        G = group_of(t, i + 1)
        gx, gy = C + grel[G][0], AXIS + grel[G][1]
        o1 = s1['off'][t]
        if t in absorbed:
            px, py = gx + o1, gy
            ww = wt(t)
            items.append(('tok', t, lerp(inline[t], px, ww), lerp(AXIS, py, ww), 1.0, smooth(u, 0.05, 0.55)))
        else:
            items.append(('tok', t, gx + lerp(s0['off'][t], o1, s), gy, 1.0, 1.0))
    if i > 0:  # brackets riding down with the old numerator, dropped on the way
        old = s0['top'] + s0['bot']; new = set(s1['top'] + s1['bot'])
        for t in old:
            if t in new: continue
            G = group_of(t, i)
            gx, gy = C + grel[G][0], AXIS + grel[G][1]
            hw = gw[G] / 2
            edge = -hw - width(t) / 2 if t[0] == 'p' else hw + width(t) / 2
            items.append(('tok', t, gx + lerp(s0['off'][t], edge, s), gy, 1 - smooth(u, 0.05, 0.55), 0.0))
    for t in s0['pre'] + s0['post']:
        if t in absorbed: continue
        al = 1 - fade if t in removed else 1.0
        xx = s0['pos'][t] if t in removed else inline[t]   # fading brackets stay put
        items.append(('tok', t, xx, AXIS, al, 0.0))
    return items

def static_state(i, fix=None):
    return frame_state(0, 0.0, fix) if i == 0 else frame_state(i - 1, 1.0, fix)

# ---------- drawing ----------
def draw_line(ctx, x0, y0, x1, y1, alpha):
    ctx.set_source_rgba(0, 0, 0, alpha); ctx.set_line_width(LINE)
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()

def draw_char(ctx, ch, x, y, alpha, rgb=None):
    xb, yb, w, h, xa, ya = ext(ch)
    ctx.set_source_rgba(*(rgb or colour_of(ch)), alpha)
    if ch in '()':
        # centre parens on the axis
        ctx.move_to(x - xa / 2, y - (yb + h / 2))
    else:
        # digits: baseline so digit sits like in TeX (axis ~0.25em above baseline)
        ctx.move_to(x - xa / 2, y + 0.25 * S)
    ctx.show_text(ch)

def draw_text(ctx, txt, x, y, rgb):
    # a string such as '5!!', centred at x, digits on the TeX baseline
    xa = _ctx.text_extents(txt)[4]
    ctx.set_source_rgb(*rgb); ctx.move_to(x - xa / 2, y + 0.25 * S); ctx.show_text(txt)

def draw_slashx(ctx, x, y, morph, alpha):
    # slash: direction 68deg, half-length; cross: 45 and 135 deg
    ang = math.radians(lerp(66, 45, morph))
    L1 = lerp(0.54 * S, 0.24 * S, morph)
    dx, dy = L1 * math.cos(ang), -L1 * math.sin(ang)
    draw_line(ctx, x - dx, y - dy, x + dx, y + dy, alpha)
    if morph > 0:
        L2 = 0.24 * S * morph
        c = math.cos(math.radians(135)); sn = -math.sin(math.radians(135))
        draw_line(ctx, x - L2 * c, y - L2 * sn, x + L2 * c, y + L2 * sn, alpha)

def draw_items(ctx, items):
    for it in items:
        if it[0] == 'rhs':
            continue
        if it[0] == 'line':
            draw_line(ctx, *it[1:5], it[5])
        else:
            _, t, x, y, al, morph = it
            if t[0] == 'd': draw_char(ctx, t[1], x, y, al)
            elif t[0] == 'p': draw_char(ctx, '(', x, y, al)
            elif t[0] == 'q': draw_char(ctx, ')', x, y, al)
            elif t[0] == 's': draw_slashx(ctx, x, y, morph, al)

def rhs_items(x_left):
    st = stages[N - 1]
    bw = st['A'] * 2
    C = x_left + bw / 2
    items = [('line', C - st['A'], AXIS, C + st['A'], AXIS, 1.0)]
    for t in st['top']: items.append(('tok', t, C + st['off'][t], AXIS - B_ROW, 1.0, 1.0))
    for t in st['bot']: items.append(('tok', t, C + st['off'][t], AXIS + B_ROW, 1.0, 1.0))
    return items

EQ_GAP = 0.3 * S
def render(items, W, H, ox, oy):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(1, 1, 1); ctx.paint()
    ctx.select_font_face(FONT); ctx.set_font_size(S)
    ctx.translate(ox, oy)
    draw_items(ctx, items)
    # equals sign and right-hand side: they sit at the far end of the right-hand line
    XE = next((it[1] for it in items if it[0] == 'rhs'), XR)
    draw_char(ctx, '=', XE + EQ_GAP + adv('=') / 2, AXIS, 1.0)
    x3 = XE + 2 * EQ_GAP + adv('=')        # result: just N!!/(N-1)!!
    hw = max(_ctx.text_extents('%d!!' % N)[4], _ctx.text_extents('%d!!' % (N - 1))[4]) / 2 + GAP
    draw_line(ctx, x3, AXIS, x3 + 2 * hw, AXIS, 1.0)
    draw_text(ctx, '%d!!' % N, x3 + hw, AXIS - B_ROW, TOPC)
    draw_text(ctx, '%d!!' % (N - 1), x3 + hw, AXIS + B_ROW, BOTC)
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(H, surf.get_stride() // 4, 4)
    return buf[:, :W, 2::-1][:, :, :3].copy()  # BGRx -> RGB

def schedule():
    sch = [(0, 0.0)] * round(HOLD0 * FPS)
    for i, T in enumerate(SEG_T):
        n = round(T * FPS)
        sch += [(i, k / n) for k in range(1, n + 1)]
    return sch + [(N - 2, 1.0)] * round(HOLD1 * FPS)

def erode(v, r): return np.array([v[max(0, k - r):k + r + 1].min() for k in range(len(v))])
def box(v, r):   return np.array([v[max(0, k - r):k + r + 1].mean() for k in range(len(v))])
def back(v, r):  return np.array([v[max(0, k - r):k + 1].mean() for k in range(len(v))])

SMOOTH = True   # False gives the previous layout (waiting numbers get pushed back)
def timeline():
    sch = schedule()
    GEO.clear()
    raw = [frame_state(i, u) for i, u in sch]
    if not SMOOTH: return raw
    C, L, W, R, PW, I, U = (np.array(v) for v in zip(*GEO))
    # reel centre: only moves left (as the fraction grows) until the last number is in,
    # then settles against the equals sign
    Cm = np.minimum.accumulate(C)       # the reel never moves right, also not at the end
    Cs = box(box(erode(Cm, 6), 3), 3)
    # left line: its far end (the first number) only moves right
    lim = Cs + L - W
    X = back(back(np.minimum.accumulate(lim[::-1])[::-1], 10), 10)
    # right line (closing brackets): its far end only moves left, towards the reel
    zl = Cs + R + PW
    Z = back(back(np.maximum.accumulate(zl[::-1])[::-1], 10), 10)
    frames = [frame_state(i, u, (Cs[k], X[k] + W[k], Z[k])) for k, (i, u) in enumerate(sch)]
    return one_way_reel_in(frames, sch)

def mavg(v, r):  # centred moving average, ends padded with the end values
    p = np.concatenate([[v[0]] * r, v, [v[-1]] * r])
    return np.convolve(p, np.ones(2 * r + 1) / (2 * r + 1), mode='valid')

def one_way_reel_in(frames, sch):
    """a number being reeled in leaves the line only upwards and to the right:
    it never dips below the line and never moves left"""
    for i, toks in ABSORB.items():
        ks = [k for k, (ii, uu) in enumerate(sch) if ii == i and uu > 0]
        us = np.array([sch[k][1] for k in ks])
        k_num = 'd%d' % (i + 2)
        for t in [k_num]:           # the number itself; its bracket and slash follow it
            idx = [[j for j, it in enumerate(frames[k]) if it[0] == 'tok' and it[1] == t][0] for k in ks]
            x = np.array([frames[k][j][2] for k, j in zip(ks, idx)])
            y = np.array([frames[k][j][3] for k, j in zip(ks, idx)])
            xm = np.minimum(np.maximum.accumulate(x), x[-1])   # only right, ends in its slot
            ym = np.maximum(np.minimum.accumulate(y), y[-1])   # only up (screen y down)
            # no sliding along the line first: right and up start at the same moment
            rise = np.nonzero(ym < ym[0] - 1e-6)[0]
            k0 = rise[0] if len(rise) else len(ym) - 1
            bl = np.array([smooth(q, k0, k0 + 10) for q in range(len(xm))])
            xm = xm[0] + (xm - xm[0]) * bl
            xs, ys = mavg(xm, 4), mavg(ym, 4)
            ramp = np.array([smooth(uu, 0.8, 1.0) for uu in us])  # land exactly in the slot
            xs += ramp * (xm - xs); ys += ramp * (ym - ys)
            xs = np.maximum.accumulate(xs); ys = np.minimum.accumulate(ys)
            for k, j, xx, yy in zip(ks, idx, xs, ys):
                it = frames[k][j]
                frames[k][j] = (it[0], it[1], xx, yy, it[4], it[5])
            # bracket before the number: same distance as on the line, all the way up
            # slash after it: its distance changes only as it turns into a x
            row = stages[i + 1]['off']
            for f in toks:
                if f == k_num or f[0] == 'q': continue
                for k, j, xx, yy in zip(ks, idx, xs, ys):
                    jj = [q for q, it in enumerate(frames[k]) if it[0] == 'tok' and it[1] == f][0]
                    it = frames[k][jj]
                    if f[0] == 'p':
                        off = row[f] - row[k_num]
                    else:
                        line_gap = (width(k_num) + SLASH_W) / 2
                        off = lerp(line_gap, row[f] - row[k_num], it[5])
                    frames[k][jj] = (it[0], it[1], xx + off, yy, it[4], it[5])
    return frames

if __name__ == '__main__':
    import sys
    frames = timeline()
    W0, H0 = int((8 + 4.5 * N) * S), int(4 * S)
    ox, oy = int((3 + 2.6 * N) * S), int(2 * S)
    imgs = [render(f, W0, H0, ox, oy) for f in frames]
    ink = np.zeros((H0, W0), bool)
    for im in imgs: ink |= im.min(axis=2) < 250
    ys, xs = np.where(ink)
    m = int(0.25 * S)
    y0, y1 = ys.min() - m, ys.max() + m; x0, x1 = xs.min() - m, xs.max() + m
    imgs = [im[y0:y1, x0:x1].copy() for im in imgs]
    for im in imgs: im[im.min(axis=2) >= 246] = 255   # clean white background
    out = sys.argv[1] if len(sys.argv) > 1 else 'reeling_in_reciprocals.gif'
    # merge identical consecutive frames into longer delays
    pil, durs = [], []
    for im in imgs:
        if pil and np.array_equal(np.asarray(pil[-1]), im):
            durs[-1] += 1000 // FPS
        else:
            pil.append(Image.fromarray(im)); durs.append(1000 // FPS)
    PAL = Image.fromarray(np.concatenate([np.asarray(p) for p in pil[::10]], 0)).quantize(colors=48, method=Image.Quantize.MEDIANCUT)
    pp = PAL.getpalette()[:48 * 3]
    k = max(range(48), key=lambda j: sum(pp[3 * j:3 * j + 3]))
    pp[3 * k:3 * k + 3] = [255, 255, 255]; PAL.putpalette(pp)   # pure white background
    pal = [Image.fromarray(np.asarray(p)).quantize(palette=PAL, dither=Image.Dither.NONE) for p in pil]
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=durs, loop=0, optimize=False, disposal=1)
    print(len(imgs), 'frames', imgs[0].shape, out)
