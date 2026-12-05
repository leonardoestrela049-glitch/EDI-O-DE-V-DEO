"""Gráficos em PIL/numpy para composição quadro a quadro (texto, cartões de vidro, caixas de legenda).

Convenção: camadas RGBA float32 PRÉ-MULTIPLICADAS em 0–1, quadros RGB float32 0–1.
"""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FD = "/usr/share/fonts/opentype/inter/"
_cache = {}


def font(name, size):
    k = (name, int(size))
    if k not in _cache:
        _cache[k] = ImageFont.truetype(FD + name, int(size))
    return _cache[k]


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def to_layer(img):
    """PIL RGBA -> float32 pré-multiplicado."""
    a = np.asarray(img, np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    return a


def text_size(txt, f, tracking=0):
    w = f.getlength(txt) + tracking * max(0, len(txt) - 1)
    asc, desc = f.getmetrics()
    return w, asc, desc


def draw_text(d, xy, txt, f, fill, tracking=0, ss=1):
    """desenha com espaçamento entre letras (tracking em px da resolução final)."""
    x, y = xy
    if tracking == 0:
        d.text((x, y), txt, font=f, fill=fill)
        return
    for ch in txt:
        d.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch) + tracking * ss


def text_layer(lines, pad=40, ss=2, shadow=None, glow=None, align="center", line_gap=0):
    """lines: lista de dicts {txt, font, size, fill, tracking, grad(opcional: (cor_topo, cor_base))}.
    Retorna (layer, (ancora_x, ancora_y)) com âncora no centro do bloco de texto."""
    rows = []
    for ln in lines:
        f = font(ln["font"], ln["size"] * ss)
        w, asc, desc = text_size(ln["txt"], f, ln.get("tracking", 0) * ss)
        bb = f.getbbox(ln["txt"])
        rows.append((ln, f, w, bb))
    W = int(max(r[2] for r in rows) + 2 * pad * ss)
    hs = [(r[3][3] - r[3][1]) for r in rows]
    H = int(sum(hs) + line_gap * ss * (len(rows) - 1) + 2 * pad * ss)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = pad * ss
    for (ln, f, w, bb), h in zip(rows, hs):
        x = (W - w) / 2 if align == "center" else pad * ss
        top = y - bb[1]
        if "grad" in ln:
            m = Image.new("L", (W, H), 0)
            draw_text(ImageDraw.Draw(m), (x, top), ln["txt"], f, 255, ln.get("tracking", 0), ss)
            c0, c1 = np.array(hexrgb(ln["grad"][0]), np.float32), np.array(hexrgb(ln["grad"][1]), np.float32)
            yy = np.clip((np.arange(H) - y) / max(h, 1), 0, 1)[:, None, None]
            col = (c0 * (1 - yy) + c1 * yy) * np.ones((1, W, 1))
            g = Image.fromarray(np.dstack([col, np.asarray(m)]).astype(np.uint8), "RGBA")
            img = Image.alpha_composite(img, g)
        else:
            draw_text(ImageDraw.Draw(img), (x, top), ln["txt"], f, ln["fill"], ln.get("tracking", 0), ss)
        y += h + line_gap * ss
    if glow is not None:
        col, rad, op = glow
        a = img.split()[3].filter(ImageFilter.GaussianBlur(rad * ss))
        gl = Image.new("RGBA", img.size, hexrgb(col) + (0,)); gl.putalpha(a.point(lambda v: int(v * op)))
        img = Image.alpha_composite(gl, img)
    if shadow is not None:
        rad, op, dy = shadow
        a = img.split()[3].filter(ImageFilter.GaussianBlur(rad * ss))
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * op)))
        sh = sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -dy * ss))
        img = Image.alpha_composite(sh, img)
    img = img.resize((W // ss, H // ss), Image.LANCZOS)
    return to_layer(img)


def rrect_mask(w, h, r, ss=3):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], r * ss, fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255


def transform_layer(L, scale=1.0, rot=0.0, blur=0.0):
    """escala/rotação em torno do centro + desfoque. Devolve nova camada (pode crescer)."""
    h, w = L.shape[:2]
    if scale != 1.0 or rot != 0.0:
        nw, nh = int(np.ceil(w * scale)) + 4, int(np.ceil(h * scale)) + 4
        M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
        M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
        L = cv2.warpAffine(L, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if blur > 0.3:
        k = int(blur * 3) * 2 + 1
        L = cv2.GaussianBlur(L, (k, k), blur)
    return L


def over(frame, L, cx, cy, alpha=1.0, under=None):
    """compõe camada pré-multiplicada L centrada em (cx, cy). under: máscara 0–1 do tamanho do quadro
    que ESCONDE a camada (texto atrás da pessoa)."""
    if alpha <= 0.003:
        return frame
    H, W = frame.shape[:2]; h, w = L.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    fx0, fy0, fx1, fy1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if fx1 <= fx0 or fy1 <= fy0:
        return frame
    sub = L[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0] * alpha
    if under is not None:
        sub = sub * (1 - under[fy0:fy1, fx0:fx1, None])
    roi = frame[fy0:fy1, fx0:fx1]
    roi *= 1 - sub[..., 3:4]
    roi += sub[..., :3]
    return frame


def frosted(frame, x0, y0, w, h, r, tint=(0.05, 0.05, 0.06), tint_a=0.55, blur=18, alpha=1.0,
            border=(1, 1, 1), border_a=0.16, mask_cache={}):
    """cartão de vidro fosco: desfoca o que está atrás, escurece e aplica borda fina."""
    if alpha <= 0.003:
        return frame
    H, W = frame.shape[:2]
    x0, y0 = int(round(x0)), int(round(y0))
    if x0 >= W or y0 >= H or x0 + w <= 0 or y0 + h <= 0:
        return frame
    key = (w, h, r)
    if key not in mask_cache:
        m = rrect_mask(w, h, r)
        inner = np.zeros_like(m); inner[2:-2, 2:-2] = rrect_mask(w - 4, h - 4, max(1, r - 2))
        mask_cache[key] = (m, np.clip(m - inner, 0, 1))
    m, edge = mask_cache[key]
    m = m * alpha; edge = edge * alpha
    pad = blur * 2
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x0 + w + pad), min(H, y0 + h + pad)
    big = frame[Y0:Y1, X0:X1]
    k = int(blur * 3) * 2 + 1
    bl = cv2.GaussianBlur(big, (k, k), blur)
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    sb = bl[cy0 - Y0:cy1 - Y0, cx0 - X0:cx1 - X0]
    mm = m[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0, None]
    ee = edge[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0, None]
    glass = sb * (1 - tint_a) + np.array(tint, np.float32) * tint_a
    roi = frame[cy0:cy1, cx0:cx1]
    roi[:] = roi * (1 - mm) + glass * mm
    roi[:] = roi * (1 - ee * border_a) + np.array(border, np.float32) * ee * border_a
    return frame


def soft_plate(w, h, strength=0.55):
    """placa escura difusa (gradiente elíptico) para dar leitura ao texto sem caixa visível."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.clip(1 - r, 0, 1) ** 1.6 * strength
    L = np.zeros((h, w, 4), np.float32); L[..., 3] = a
    return L


def ease_out_cubic(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def ease_out_back(u, s=1.7):
    u = min(max(u, 0.0), 1.0)
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


def ease_in_out(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def ease_in_cubic(u):
    u = min(max(u, 0.0), 1.0)
    return u ** 3
