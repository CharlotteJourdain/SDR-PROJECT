

import os
import numpy as np

RUTA = r"C:\Users\kiara\Documents\4.teleko\DigitalComunication\Wifi_Project_Baseband_recordings\Sample2_20MHz_Channel6.bin"   # <- cámbiala
FORMATO = "fc32"      # "fc32" (complex float32) o "int16" (IQ intercalado)
FS = 20e6
MAX_S = 5             # segundos de captura a analizar
CH = 2_000_000        # tamaño de bloque (múltiplo de 80)

def leer(inicio, n):
    if FORMATO == "fc32":
        return np.fromfile(RUTA, dtype=np.complex64, count=n,
                           offset=inicio * 8).astype(np.complex128)
    raw = np.fromfile(RUTA, dtype=np.int16, count=2 * n,
                      offset=inicio * 4).astype(np.float64) / 32768
    m = len(raw) // 2
    return raw[0:2 * m:2] + 1j * raw[1:2 * m:2]

bps = 8 if FORMATO == "fc32" else 4
tam = os.path.getsize(RUTA)
total = tam // bps
print(f"Tamaño: {tam} bytes -> {total} muestras -> {total / FS:.2f} s (formato {FORMATO})")

limite = min(total, int(MAX_S * FS))
bloques, deteccion = [], []

for ini in range(0, limite, CH):
    seg = leer(ini, CH + 64)
    if len(seg) < 200:
        break
    if ini == 0:
        print(f"Primer bloque: max |x| = {np.max(np.abs(seg)):.4f}, "
              f"potencia media = {np.mean(np.abs(seg)**2):.3e}")
    pw = np.abs(seg) ** 2

    # Potencia en bloques de 4 us (80 muestras)
    n = min(len(seg), CH) // 80
    bloques.append(pw[:n * 80].reshape(n, 80).mean(axis=1))

    # Autocorrelación con retardo 16 y ventana 48 (como en el flowgraph)
    prod = seg[:-16] * np.conj(seg[16:])
    cs = np.concatenate(([0], np.cumsum(prod)))
    c = cs[48:] - cs[:-48]
    ps = np.concatenate(([0], np.cumsum(pw[16:])))
    p = ps[48:] - ps[:-48]
    m = np.abs(c) / (p + 1e-20)

    mask = (m > 0.8) & (p > 3 * np.median(p))
    d = np.diff(np.concatenate(([0], mask.astype(int), [0])))
    a = np.where(d == 1)[0]
    b = np.where(d == -1)[0]
    ok = (b - a) >= 32            # meseta de al menos 32 muestras (1,6 us)
    deteccion.extend((ini + a[ok]).tolist())

pot = np.concatenate(bloques)
suelo = np.median(pot)
act = pot > 4 * suelo
cambios = np.diff(act.astype(int))
ini_r = np.where(cambios == 1)[0] + 1
fin_r = np.where(cambios == -1)[0] + 1
k = min(len(ini_r), len(fin_r))
dur = (fin_r[:k] - ini_r[:k]) * 4.0   # microsegundos

print(f"\nSuelo de ruido (mediana): {suelo:.3e}")
print(f"Bloques sobre el umbral: {act.sum()} de {len(act)} ({100 * act.mean():.2f} %)")
print(f"Ráfagas detectadas: {k}")
if k:
    print(f"Duración us: min {dur.min():.0f}, mediana {np.median(dur):.0f}, max {dur.max():.0f}")
print(f"\nPreámbulos candidatos (meseta de autocorrelación): {len(deteccion)}")
for i in deteccion[:10]:
    print(f"  t = {i / FS * 1e3:.3f} ms")