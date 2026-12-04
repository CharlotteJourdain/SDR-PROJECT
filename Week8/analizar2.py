import os, sys
import numpy as np

RUTA = r"C:\Users\kiara\Documents\4.teleko\DigitalComunication\Wifi_Project_Baseband_recordings\Sample2_20MHz_Channel6.bin"   # <- cámbiala
if len(sys.argv) > 1:
    RUTA = sys.argv[1]
FORMATO = "fc32"      # "fc32" o "int16"
FS = 20e6
MAX_S = 10            # segundos a analizar
CH = 2_000_000        # muestras por bloque de trabajo
OVER = 60_000         # muestras extra (3 ms) para ver el final de la ráfaga

def leer(ini, n):
    if FORMATO == "fc32":
        return np.fromfile(RUTA, dtype=np.complex64, count=n,
                           offset=ini * 8).astype(np.complex128)
    raw = np.fromfile(RUTA, dtype=np.int16, count=2 * n,
                      offset=ini * 4).astype(np.float64) / 32768
    m = len(raw) // 2
    return raw[0:2 * m:2] + 1j * raw[1:2 * m:2]

def corr(seg, pw, lag, win):
    prod = seg[:-lag] * np.conj(seg[lag:])
    cs = np.concatenate(([0], np.cumsum(prod)))
    c = cs[win:] - cs[:-win]
    ps = np.concatenate(([0], np.cumsum(pw[lag:])))
    p = ps[win:] - ps[:-win]
    return np.abs(c) / (p + 1e-30), p / win

bps = 8 if FORMATO == "fc32" else 4
tam = os.path.getsize(RUTA)
total = tam // bps
limite = min(total, int(MAX_S * FS))
print(f"Tamaño: {tam} bytes -> {total/FS:.2f} s (formato {FORMATO}). Analizando {limite/FS:.2f} s")

cand, conf = [], []          # (muestra, duración_us)
suelos = []
primera = None

for ini in range(0, limite, CH):
    seg = leer(ini, CH + OVER)
    if len(seg) < 1000:
        break
    pw = np.abs(seg) ** 2
    nb = len(seg) // 80
    suelo = np.median(pw[:nb * 80].reshape(nb, 80).mean(axis=1))
    suelos.append(suelo)

    m16, p16 = corr(seg, pw, 16, 48)
    m64, _ = corr(seg, pw, 64, 64)
    mask = (m16 > 0.8) & (p16 > 4 * suelo)
    d = np.diff(np.concatenate(([0], mask.astype(int), [0])))
    a = np.where(d == 1)[0]
    b = np.where(d == -1)[0]
    ok = ((b - a) >= 64) & (a < CH)      # meseta >= 64 muestras, dentro del bloque
    a = a[ok]

    # un solo candidato por trama (agrupa los que están a < 400 muestras)
    ult = -10**9
    nbk = len(seg) // 20
    bp = pw[:nbk * 20].reshape(nbk, 20).mean(axis=1)    # potencia por 1 us
    bajo = bp < 3 * suelo
    for t0 in a:
        if t0 - ult < 400:
            continue
        ult = t0
        cand.append(ini + t0)
        k0, k1 = t0 + 150, t0 + 200
        if k1 >= len(m64):
            continue
        sel = (m64[k0:k1] > 0.7) & (m16[k0:k1] < 0.6)
        if sel.any():
            b0 = t0 // 20
            tres = bajo[b0:-2] & bajo[b0 + 1:-1] & bajo[b0 + 2:]
            idx = np.argmax(tres) if tres.any() else None
            dur = (idx * 20 - (t0 - b0 * 20)) / 20 if idx is not None else float("nan")
            conf.append((ini + t0, dur))
            if primera is None and 30 < dur < 3000:
                primera = (ini + t0, dur, seg[max(0, t0 - 400): t0 + int((dur + 20) * 20)].copy())

# quitar duplicados en los límites entre bloques
def sin_dup(lst, clave):
    lst = sorted(lst, key=clave)
    out = []
    for e in lst:
        if not out or clave(e) - clave(out[-1]) >= 400:
            out.append(e)
    return out
cand = sin_dup(cand, lambda e: e)
conf = sin_dup(conf, lambda e: e[0])
conf = [(s0, d + 4) for s0, d in conf]   # corrección empírica de ~4 us del inicio de meseta
if primera is not None:
    primera = (primera[0], primera[1] + 4, primera[2])

print(f"\nSuelo de ruido típico: {np.median(suelos):.3e}")
print(f"Candidatos con meseta de autocorrelación (>=64 muestras): {len(cand)}")
print(f"Candidatos confirmados por el preámbulo largo (LTF): {len(conf)}")
if conf:
    dur = np.array([c[1] for c in conf])
    dur = dur[~np.isnan(dur)]
    if len(dur):
        print(f"Duración estimada (us): min {dur.min():.0f}, mediana {np.median(dur):.0f}, max {dur.max():.0f}")
        ns = np.round((dur - 20) / 4).astype(int)
        print(f"N_SYM estimado: mediana {int(np.median(ns))}")
    print("Primeras confirmadas:")
    for s, du in conf[:10]:
        print(f"  t = {s / FS * 1e3:.3f} ms   duración ~ {du:.0f} us   N_SYM ~ {round((du - 20) / 4)}")

if primera is not None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        s, du, x = primera
        t = (np.arange(len(x)) - 400) / FS * 1e6
        plt.figure(figsize=(10, 4))
        plt.plot(t, 10 * np.log10(np.abs(x) ** 2 + 1e-20))
        plt.xlabel("us desde el inicio del preámbulo"); plt.ylabel("Potencia (dB)")
        plt.title(f"Trama en t = {s / FS * 1e3:.3f} ms, duración ~ {du:.0f} us")
        plt.tight_layout(); plt.savefig("primera_trama.png", dpi=130)
        print("\nGuardado primera_trama.png")
    except Exception as e:
        print("\n(No se pudo dibujar:", e, ")  -> pip install matplotlib")