import os, sys, csv
import numpy as np

RUTA = r"C:\Users\kiara\Documents\4.teleko\DigitalComunication\Wifi_Project_Baseband_recordings\Sample2_20MHz_Channel6.bin"   # <- cámbiala
if len(sys.argv) > 1:
    RUTA = sys.argv[1]
FORMATO = "fc32"      # "fc32" o "int16"
FS = 20e6
MAX_S = 10            # segundos a analizar
CH = 2_000_000        # muestras por bloque de trabajo
OVER = 60_000         # muestras extra (3 ms) para ver el final de la ráfaga
PRE = 600             # muestras previas para mirar el silencio antes de la trama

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

n_cand = n_sil = 0
conf = []            # (muestra global, duración us)
suelos = []
guardar = []         # segmentos para dibujar

for ini in range(0, limite, CH):
    start = max(0, ini - PRE)
    pre = ini - start
    seg = leer(start, pre + CH + OVER)
    if len(seg) < pre + 1000:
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
    ok = ((b - a) >= 64) & (a >= pre) & (a < pre + CH)   # bloques disjuntos
    a = a[ok]

    nbk = len(seg) // 20
    bp = pw[:nbk * 20].reshape(nbk, 20).mean(axis=1)     # potencia por 1 us
    bajo = bp < 3 * suelo
    ult = -10**9
    for t0 in a:
        if t0 - ult < 400:
            continue
        ult = t0
        n_cand += 1
        if t0 < 260:
            continue
        # flanco de subida: ~11 us de silencio justo antes (cabe en un SIFS de 16 us)
        if pw[t0 - 260:t0 - 40].mean() > 3 * suelo:
            continue
        n_sil += 1
        k0, k1 = t0 + 150, t0 + 200
        if k1 >= len(m64):
            continue
        if not ((m64[k0:k1] > 0.7) & (m16[k0:k1] < 0.6)).any():
            continue
        b0 = t0 // 20
        tres = bajo[b0:-2] & bajo[b0 + 1:-1] & bajo[b0 + 2:]
        if not tres.any():
            continue
        idx = int(np.argmax(tres))
        dur = (idx * 20 - (t0 - b0 * 20)) / 20 + 4        # corrección empírica de 4 us
        if dur < 24:                                       # una trama OFDM dura >= 24 us
            continue
        conf.append((start + t0, dur))
        if len(guardar) < 3 and dur <= 3000:
            guardar.append((start + t0, dur, seg[t0 - 400: t0 + int((dur + 20) * 20)].copy()))

print(f"\nSuelo de ruido típico: {np.median(suelos):.3e}")
print(f"Candidatos con meseta de autocorrelación: {n_cand}")
print(f"  ... que empiezan desde el silencio (flanco de subida): {n_sil}")
print(f"  ... y además confirmados por el preámbulo largo (LTF): {len(conf)}")

if conf:
    dur = np.array([c[1] for c in conf])
    ns = np.round((dur - 20) / 4).astype(int)
    print(f"Duración (us): min {dur.min():.0f}, mediana {np.median(dur):.0f}, max {dur.max():.0f}")
    print(f"N_SYM estimado: mediana {int(np.median(ns))}")
    redond = (np.round(dur / 4) * 4).astype(int)
    val, cnt = np.unique(redond, return_counts=True)
    orden = np.argsort(-cnt)[:10]
    print("\nDuraciones más repetidas (redondeadas a 4 us):")
    for i in orden:
        print(f"  {val[i]:>5} us  ->  {cnt[i]} tramas   (N_SYM ~ {round((val[i]-20)/4)})")
    print("\nPrimeras tramas confirmadas:")
    for s, du in conf[:10]:
        print(f"  t = {s / FS * 1e3:.3f} ms   duración ~ {du:.0f} us   N_SYM ~ {round((du - 20) / 4)}")
    with open("tramas.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["t_ms", "muestra", "duracion_us", "n_sym"])
        for s, du in conf:
            w.writerow([f"{s / FS * 1e3:.3f}", s, f"{du:.1f}", round((du - 20) / 4)])
    print("\nGuardado tramas.csv")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for k, (s, du, x) in enumerate(guardar, 1):
        p = np.convolve(np.abs(x) ** 2, np.ones(4) / 4, mode="same")
        t = (np.arange(len(x)) - 400) / FS * 1e6
        plt.figure(figsize=(10, 4))
        plt.plot(t, 10 * np.log10(p + 1e-12))
        plt.xlabel("us desde el inicio del preámbulo"); plt.ylabel("Potencia (dB)")
        plt.title(f"Trama en t = {s / FS * 1e3:.3f} ms, duración ~ {du:.0f} us")
        plt.tight_layout(); plt.savefig(f"trama_{k}.png", dpi=130); plt.close()
    if guardar:
        print(f"Guardadas {len(guardar)} gráficas: trama_1.png ...")
except Exception as e:
    print("(No se pudo dibujar:", e, ")")
    print("Instala matplotlib en ESTE Python: python -m pip install matplotlib")