"""Paints the README hero: a lacquer night scene set entirely in the Vietnamese alphabet.

Each cell of a 222 x 75 grid is matched to the letter whose *shape* fits it best (ink measured in
2 x 4 zones), so tone marks draw edges and stacked diacritics carry the light. The result is one
SVG: real text, CSS keyframes, no scripts.

    node render-crane.mjs <three dir> <crane dir> && python paint.py <crane dir> <fontsource dir> ../assets
"""
import sys, io, math, base64
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from contourpy import contour_generator
from html import escape

CRANE, FONTS, OUT = sys.argv[1:4]
W, H, CW, CH, FS = 1200, 720, 5.4, 9.6, 9
COLS, ROWS, PX, PY = 223, 75, 8, 16          # sampling pixels per cell
SW, SH = COLS*PX, ROWS*PY
BASE = 7.5                                    # baseline inside a cell
BG = '#0e0706'
INK = {
 'sky':   ['#2c0b08', '#4a100b', '#6f170e', '#981f12'],
 'gold':  ['#4d260c', '#8a5016', '#c98a2b', '#f0bd52', '#ffe6a3'],
 'plume': ['#a08d79', '#d6c7ab', '#f2e8d2', '#fffdf6'],
 'flight':['#a08d79', '#cdbb9f', '#e3d6bd', '#fff6e2'],
 'red':   ['#8f1c10', '#d8321b', '#ff5130', '#ff7a4d'],
 'far':   ['#3b120d', '#5d1c12', '#8c3318', '#c4632a'],
 'near':  ['#1b2a26', '#2d4a41', '#4c7565', '#e0a640'],
}
LETTERS = list(dict.fromkeys(" .,'`~^-iìíỉĩịlrtcoơòóỏõọờớởỡợôồốổỗộvyỳýỷỹỵuùúủũụưừứửữựnhkxszaàáảãạăằắẳẵặâầấẩẫậeèéẻẽẹêềếểễệdđbgpqmLTIÌÍỊCOƠƯVYUŨỤĐDNHKEÊỀẾỄỆAĂÂẨẪẬÔỔỖỘBRGQMƯỮỰ"))

# ---- the type -------------------------------------------------------------------------------
def ttf(pkg, name, chars=None):
    f = TTFont(f'{FONTS}/{pkg}/files/{name}.woff2')
    if chars:
        o = subset.Options(); o.flavor = 'woff2'; o.layout_features = []; o.hinting = False
        s = subset.Subsetter(o); s.populate(text=''.join(chars)); s.subset(f); f.flavor = 'woff2'
    else: f.flavor = None
    b = io.BytesIO(); f.save(b); return b.getvalue()
MONO = [('jetbrains-mono', f'jetbrains-mono-{s}-700-normal') for s in ('latin', 'vietnamese')]
raw = [ttf(*m) for m in MONO]; cmaps = [TTFont(io.BytesIO(b)).getBestCmap() for b in raw]
k = 10
faces = [ImageFont.truetype(io.BytesIO(b), FS*k) for b in raw]
glyphs, feats = [], []
for ch in LETTERS:
    i = next((i for i, c in enumerate(cmaps) if ord(ch) in c), None)
    if i is None: continue
    im = Image.new('L', (round(CW*k), round(CH*k))); ImageDraw.Draw(im).text((0, BASE*k), ch, 255, faces[i], anchor='ls')
    a = np.asarray(im.resize((PX, PY), Image.BOX), float)/255
    glyphs.append(ch); feats.append(a.reshape(4, 4, 2, 4).mean((1, 3)).ravel())
feats = np.array(feats); PEAK = np.percentile(feats.mean(1), 97)
def cells(img): return img.reshape(ROWS, PY, COLS, PX).transpose(0, 2, 1, 3)
def match(img):
    f = cells(img).reshape(ROWS, COLS, 4, 4, 2, 4).mean((3, 5)).reshape(ROWS*COLS, 8)*PEAK*1.25
    d = ((f[:, None]-feats[None])**2).sum(2) + 3.0*(f.mean(1)[:, None]-feats.mean(1)[None])**2
    best = np.argpartition(d, 5, 1)[:, :5]; e = np.take_along_axis(d, best, 1); o = e.argsort(1)
    best, e = np.take_along_axis(best, o, 1), np.take_along_axis(e, o, 1)
    n = (e <= e[:, :1]*1.35+.0035).cumprod(1).sum(1)       # near ties: let the cell's own dice choose
    return best[np.arange(len(d)), (DICE*n).astype(int)].reshape(ROWS, COLS), cells(img).mean((2, 3))

css, used = {}, set()
def cls(color): return css.setdefault(color, 'c%x' % len(css))
def text(idx, tone, mats, keep, cuts=(.22, .45, .68, .86)):
    """Rows of text, one per colour. mats: grid of palette names or one name."""
    out = []; layers = {}
    for r, c in zip(*np.nonzero(keep)):
        ch = glyphs[idx[r, c]]
        if ch == ' ': continue
        pal = INK[mats if isinstance(mats, str) else mats[r, c]]
        lv = min(len(pal)-1, int(np.searchsorted(cuts, tone[r, c])*len(pal)/(len(cuts)+1)))
        layers.setdefault(pal[lv], {}).setdefault(r, {})[c] = ch; used.add(ch)
    for col, rows in layers.items():
        out.append(f'<g class="{cls(col)}">' + ''.join(
            f'<text x="{min(cs)*CW:.4g}" y="{r*CH+BASE:.5g}" textLength="{(max(cs)-min(cs)+1)*CW:.4g}">' + escape(''.join(cs.get(c, " ") for c in range(min(cs), max(cs)+1)), False) + '</text>'
            for r, cs in sorted(rows.items())) + '</g>')
    return ''.join(out)
def silhouette(cov, grow=5):                   # the bird's own outline, slightly fattened, as one smooth path
    d = ''
    for ln in contour_generator(z=gaussian_filter(cov, (grow*1.2, grow))).lines(.12):
        if len(ln) > 160: d += 'M'+'L'.join(f'{x/PX*CW:.0f} {y/PY*CH:.0f}' for x, y in ln[::7])+'z'
    return d

DICE = np.random.default_rng(3).random(ROWS*COLS)
rng = np.random.default_rng(14)
def noise(w, h, sx, sy, wrap=False):
    n = gaussian_filter(rng.standard_normal((h, w)), (sy, sx), mode='wrap' if wrap else 'reflect'); n -= n.min(); return n/n.max()
yy, xx = np.mgrid[0:SH, 0:SW]; X = (xx+.5)/PX*CW; Y = (yy+.5)/SH*H
MX, MY, MR = 742, 306, 286                     # the drum moon
rad = np.hypot(X-MX, Y-MY); WATER = 60         # first water row

# ---- sky: cinnabar lacquer, rubbed back around the moon ----------------------------------------
strokes = noise(SW, SH, 70, 5); grain = noise(SW, SH, 9, 4)
glow = np.exp(-np.clip(rad-MR, 0, None)/210)
sky = np.clip((.10+.95*glow)*(.30+.9*strokes)*(.55+.8*grain), 0, 1)*np.clip((rad-MR-7)/10, 0, 1)
idx, tone = match(sky*.9); keep = np.zeros((ROWS, COLS), bool); keep[:WATER] = 1
SKY = text(idx, tone*1.25, 'sky', keep)

# ---- the moon: a Đông Sơn drum face, fourteen rays, fourteen Lạc birds ---------------------------
N14 = 2*math.pi/14; BW, BH = 420, 260
def band(draw):
    im = Image.new('L', (BW*3, BH)); d = ImageDraw.Draw(im)
    for s in range(3): draw(d, s*BW)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), float)[:, BW:2*BW]/255
def lac(d, o):                                 # Lạc bird: long bill, crest, swept wing, fan tail
    P = lambda *p: [(o+x*BW/100, y*BH/100) for x, y in p]
    d.polygon(P((2, 43), (27, 34), (33, 37), (27, 44)), 255)
    d.polygon(P((26, 36), (33, 28), (47, 12), (41, 32), (38, 45), (30, 45)), 255)
    d.polygon(P((33, 38), (47, 45), (68, 49), (70, 62), (50, 64), (38, 54)), 255)
    d.polygon(P((45, 48), (52, 10), (66, 3), (63, 30), (68, 50)), 255)
    d.polygon(P((47, 60), (50, 98), (63, 90), (67, 60)), 255)
    d.polygon(P((67, 50), (96, 38), (99, 50), (97, 68), (68, 61)), 255)
    d.ellipse([*P((29, 36))[0], *P((32.5, 40.5))[0]], 0)
    for x in (54, 59): d.line(P((x, 14), (x+3, 46)), 0, 7)
    for y in (48, 57): d.line(P((74, 54+(y-52)*.3), (97, y)), 0, 7)
def rings(d, o):
    for j in range(4):
        x = o+(j+.5)*BW/4; d.ellipse([x-44, 60, x+44, 200], outline=255, width=20); d.ellipse([x-12, 110, x+12, 150], fill=255)
def saw(d, o):
    for j in range(5):
        x = o+j*BW/5; d.polygon([(x, 250), (x+BW/10, 10), (x+BW/5, 250)], 255)
def ladder(d, o):
    for j in range(8): d.rectangle([o+j*BW/8, 20, o+j*BW/8+24, 240], fill=255)
B = {'bird': band(lac), 'rings': band(rings), 'saw': band(saw), 'ladder': band(ladder)}
th0 = np.arctan2(Y-MY, X-MX); R = rad/MR
base = .42+.16*noise(SW, SH, 26, 14)
def drum(phase):
    th = th0+phase*N14; u = np.mod(th/N14, 1); im = base.copy()
    ray = .30*(1-np.abs(u-.5)*2)**.62*.98
    star = np.where(R < .075+ray*.93, 1., 0.); im = np.where(R < .36, .24, im); im = np.maximum(im, star*(1.05-R*.5))
    def put(name, r0, r1, lit, dark):
        nonlocal im
        m = (R >= r0) & (R < r1); v = (r1-R)/(r1-r0)
        s = B[name][np.clip((v*BH).astype(int), 0, BH-1), np.clip((u*BW).astype(int), 0, BW-1)]
        im = np.where(m, dark+(lit-dark)*s, im)
    put('rings', .385, .465, .98, .27); put('ladder', .485, .525, .9, .30)
    put('bird', .545, .835, 1.08, .13); put('rings', .855, .915, .98, .27); put('saw', .93, .98, .92, .24)
    for r in (.372, .475, .54, .843, .922, .988): im = np.where(np.abs(R-r) < .0075, .92, im)
    return np.where(R < 1, np.clip(im*(1.06-.30*(X-MX+MR)/(2*MR)+.0), 0, 1), 0)
disc = cells((R < 1).astype(float)).mean((2, 3)) > .35
drumkeep = disc.copy(); drumkeep[WATER:] = 0

# ---- Hạ Long: karsts that drift past as the crane flies ------------------------------------------
def karst(seed, base_y, lo, hi, n, kind, rim):
    g = np.random.default_rng(seed); prof = np.zeros(SW); x = np.arange(SW)
    for i in range(n):
        c = (i+g.uniform(.1, .9))/n*SW; w = g.uniform(45, 125); h = g.uniform(lo, hi)
        dx = (x-c+SW/2) % SW-SW/2; prof = np.maximum(prof, h*np.clip(1-np.abs(dx/w)**g.uniform(2.6, 5), 0, 1)**.55)
    j = gaussian_filter(g.standard_normal(SW), 5, mode='wrap'); prof += j/j.std()*5*(prof > 4)
    top = base_y-np.maximum(prof, 3); y = Y[:, :1]; depth = y-top[None]
    t = noise(SW, SH, 5, 22, True)*.62+noise(SW, SH, 16, 5, True)*.45
    slope = np.gradient(prof)[None]
    im = np.where(depth > 0, np.clip(rim*np.exp(-np.clip(depth, 0, None)/9)+(.52*t+np.clip(slope*.12, -.12, .26))*np.exp(-depth/170), 0, 1), 0)
    ix, tn = match(im); kp = cells((depth > -2).astype(float)).mean((2, 3)) > .3; kp[WATER:] = 0
    path = 'M0 %d' % (round(WATER*CH))+''.join(f'L{a/SW*W:.4g} {top[a]:.4g}' for a in range(0, SW, 6))+f'L{W} {top[0]:.4g}V{WATER*CH:.0f}z'
    return f'<path d="{path}" fill="{BG}"/>'+text(ix, tn*1.15, kind, kp, (.2, .38, .56, .74))
FAR = karst(5, WATER*CH, 40, 150, 9, 'far', .75); NEAR = karst(23, WATER*CH, 30, 118, 5, 'near', .9)

# ---- water ------------------------------------------------------------------------------------
NW = 24; wn = [(g:=rng.uniform)(.006, .03) for _ in range(9)]; wp = [(rng.uniform(.10, .34), rng.uniform(0, 6.28), rng.choice([-2, -1, 1, 2])) for _ in wn]
def water(i):
    d = (Y-WATER*CH)/(H-WATER*CH); s = sum(np.sin(X*a*(1.5-.7*d)+Y*b+p+m*i/NW*6.28318) for a, (b, p, m) in zip(wn, wp))/3.1
    spread = 120+230*d; path = np.exp(-((X-MX)/spread)**2)
    im = np.clip(path*(.62+.75*s)+.10+.16*s, 0, 1)*np.clip((X-120)/520, .25, 1)
    return np.where(d >= 0, im, 0), path
wkeep = np.zeros((ROWS, COLS), bool); wkeep[WATER:] = 1

# ---- assemble ------------------------------------------------------------------------------------
def film(frames, dur, name):
    n = len(frames)
    css_ = f'@keyframes {name}{{0%{{visibility:visible}}{100/n:.4f}%,to{{visibility:hidden}}}}.{name}{{visibility:hidden;animation:{name} {dur}s step-end infinite}}'
    return css_, ''.join(f'<g class="{name}" style="animation-delay:{(i-n)*dur/n:.3f}s">{f}</g>' for i, f in enumerate(frames))
ND = 30
drums = []
for i in range(ND):
    ix, tn = match(drum(i/ND)); drums.append(text(ix, tn*1.12, 'gold', drumkeep))
waters = []
for i in range(NW):
    im, p = water(i); ix, tn = match(im); mt = np.where(cells(p).mean((2, 3)) > .22, 'gold', 'sky')
    waters.append(text(ix, tn*1.2, mt, wkeep))
import glob
cranes = []; KINDS = [(.1, 'plume'), (.3, 'flight'), (.5, 'red'), (.7, 'flight'), (.9, 'gold')]
S = 1.16; CXo, CYo = -262, -112
for fn in sorted(glob.glob(f'{CRANE}/*.png')):
    a = np.asarray(Image.open(fn).convert('RGB').resize((round(SW*S), round(SH*S)), Image.LANCZOS), float)/255
    pad = np.zeros((SH, SW, 3)); 
    ox, oy = CXo+0, CYo+0
    ys = np.arange(SH)-oy; xs = np.arange(SW)-ox; ok = (ys >= 0) & (ys < a.shape[0]); okx = (xs >= 0) & (xs < a.shape[1])
    pad[np.ix_(ok, okx)] = a[np.ix_(ys[ok], xs[okx])]
    cov = cells(pad[..., 2]).mean((2, 3)); lum = pad[..., 0]
    ix, _ = match(np.clip((lum-.10)*1.75, 0, 1)); tn = cells(lum).mean((2, 3))/np.maximum(cov, .2)
    km = cells(pad[..., 1]).mean((2, 3))/np.maximum(cov, 1e-3)
    mt = np.array([v for _, v in KINDS], object)[np.abs(km[..., None]-np.array([q for q, _ in KINDS])).argmin(-1)]
    body = cov > .10
    cranes.append(f'<path d="{silhouette(pad[..., 2])}" fill="{BG}"/>'+text(ix, tn, mt, body, (.34, .50, .68)))

def word(s, pkg, name, size, x, y, fill, track=0):
    f = TTFont(f'{FONTS}/{pkg}/files/{name}.woff2'); gs = f.getGlyphSet(); cm = f.getBestCmap(); k = size/f['head'].unitsPerEm; d = ''
    for ch in s:
        g = cm[ord(ch)]; p = SVGPathPen(gs, lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')); gs[g].draw(TransformPen(p, (k, 0, 0, -k, x, y))); d += p.getCommands(); x += gs[g].width*k+track
    return f'<path fill="{fill}" d="{d}"/>', x
name, xe = word('LUCAS VU', 'phudu', 'phudu-latin-800-normal', 150, 42, 680, '#fff6e2')
c1, D = film(drums, 6.6, 'd'); c2, w = film(waters, 4, 'w'); c3, C = film(cranes, 2.7, 'k')
fonts = ''
for i, m in enumerate(MONO):
    own = [c for c in used | {' '} if next(j for j, cm in enumerate(cmaps) if ord(c) in cm) == i]
    fonts += f"@font-face{{font-family:m{i};src:url(data:font/woff2;base64,{base64.b64encode(ttf(*m, own)).decode()})}}"
style = fonts+f"text{{font:700 {FS}px m0,m1,monospace;white-space:pre}}"+''.join(f'.{v}{{fill:{c}}}' for c, v in css.items())+c1+c2+c3+f"""
@keyframes pan{{to{{transform:translateX(-{W}px)}}}}.far{{animation:pan 150s linear infinite}}.near{{animation:pan 64s linear infinite}}
@keyframes glide{{50%{{transform:translate(46px,-9px)}}}}.glide{{animation:glide 19s ease-in-out infinite}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.d:first-child,.w:first-child,.k:nth-child(13){{visibility:visible}}}}"""
twice = lambda c, s: f'<g class="{c}"><g id="{c}">{s}</g><use href="#{c}" x="{W}"/></g>'
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t s"><title id="t">Lucas Vu, design engineer</title><desc id="s">A sarus crane, the red-headed crane of the Mekong Delta, flies past a golden moon shaped like a Dong Son bronze drum, over the karst islands of Ha Long Bay. Every mark is a letter of the Vietnamese alphabet.</desc><style>{style}</style><radialGradient id="h"><stop offset=".44" stop-color="#5a130b"/><stop offset=".62" stop-color="#330d08"/><stop offset="1" stop-color="{BG}"/></radialGradient><clipPath id="v"><rect width="{W}" height="{H}" rx="14"/></clipPath><g clip-path="url(#v)"><rect width="{W}" height="{H}" fill="{BG}"/><circle cx="{MX}" cy="{MY}" r="620" fill="url(#h)"/>{SKY}<circle cx="{MX}" cy="{MY}" r="{MR}" fill="#341a08"/><g>{D}</g>{twice("far", FAR)}{twice("near", NEAR)}<rect y="{WATER*CH}" width="{W}" height="200" fill="{BG}"/><g>{w}</g><g class="glide">{C}</g><g stroke="{BG}" stroke-width="16" stroke-linejoin="round" paint-order="stroke">{name}</g></g></svg>'''
open(f'{OUT}/hero.svg', 'w').write(svg)
print(f'{len(svg)/1e6:.2f} MB', len(used), 'letters', sum(svg.count(f'<text') for _ in [0]), 'rows; name ends', round(xe))
