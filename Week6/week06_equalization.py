import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

# Receiver parameters
SAMPLE_RATE = 20e6
CHANNEL = 36
SYNC_THRESHOLD = 0.56
SYNC_LENGTH = 320
DELAY = 320
NS = 8

# Read FFT vectors recorded before the Frame Equalizer
v = np.fromfile("week05_fft.bin", np.complex64)
v = v.reshape(-1, 64).astype(np.complex128)

# Pilot and DATA subcarriers
PIL_K = np.array([-21, -7, 7, 21])

DATA_K = np.array([
    k for k in range(-26, 27)
    if k != 0 and k not in PIL_K
])

IDX_DATA = DATA_K + 32

# Known IEEE 802.11 Long Training Sequence
L = np.array([
     1,  1, -1, -1,  1,  1, -1,  1,
    -1,  1,  1,  1,  1,  1,  1, -1,
    -1,  1,  1, -1,  1, -1,  1,  1,
     1,  1,  0,  1, -1, -1,  1,  1,
    -1,  1, -1,  1, -1, -1, -1, -1,
    -1,  1,  1, -1, -1,  1, -1,  1,
    -1,  1,  1,  1,  1
])

LFULL = np.zeros(64)
LFULL[np.arange(-26, 27) + 32] = L

# Detect active OFDM bursts
used = [i for i in range(6, 59) if i != 32]

energy = np.sum(np.abs(v[:, used]) ** 2, axis=1)
energy_threshold = 0.2 * np.percentile(energy, 99)

mask = energy > energy_threshold

starts = np.flatnonzero(
    mask & ~np.r_[False, mask[:-1]]
)

ends = np.flatnonzero(
    mask & ~np.r_[mask[1:], False]
)

lengths = ends - starts + 1

starts = starts[lengths >= 3 + NS]
starts = starts[starts + 3 + NS <= len(v)]

print("FFT vectors:", len(v))
print("Detected bursts:", len(starts))

if len(starts) == 0:
    raise SystemExit("No frames detected.")

# Extract LTS1, LTS2, SIGNAL and DATA symbols
idx = starts[:, None] + np.arange(3 + NS)[None, :]
V = v[idx]

# Estimate the channel from the two Long Training Symbols
H = ((V[:, 0] + V[:, 1]) / 2) * LFULL

H[:, LFULL == 0] = 1.0
H[np.abs(H) < 1e-9] = 1.0

# DATA symbols before channel equalization
before = V[:, 3:, IDX_DATA]

# DATA symbols after LS channel equalization
after = before / H[:, None, IDX_DATA]

# Keep frames with reasonable equalized energy
mean_power = np.mean(np.abs(after) ** 2, axis=(-1, -2))

ok = (mean_power > 0.2) & (mean_power < 3.0)

n_frames = np.sum(ok)

print("Accepted frames:", n_frames, "/", len(ok))

if n_frames == 0:
    raise SystemExit("No correctly aligned frames.")

before = before[ok].ravel()
after = after[ok].ravel()

# Normalize both constellations for comparison
before_norm = before / np.sqrt(
    np.mean(np.abs(before) ** 2)
)

after_norm = after / np.sqrt(
    np.mean(np.abs(after) ** 2)
)

# RMS EVM relative to nearest BPSK point
def rms_evm(x):
    ref = np.where(x.real >= 0, 1.0, -1.0)

    return np.sqrt(
        np.sum(np.abs(x - ref) ** 2)
        / np.sum(np.abs(ref) ** 2)
    )

evm_before = rms_evm(before_norm)
evm_after = rms_evm(after_norm)

improvement = (
    (evm_before - evm_after)
    / evm_before
    * 100
)

print(f"EVM before equalization: {evm_before:.4f}")
print(f"EVM after equalization : {evm_after:.4f}")
print(f"EVM improvement        : {improvement:.2f} %")

# Average channel estimate over accepted frames
H_mean = np.mean(H[ok], axis=0)

active_k = np.array([
    k for k in range(-26, 27)
    if k != 0
])

active_idx = active_k + 32

# Figure 1: estimated channel magnitude
plt.figure(figsize=(10, 5))

plt.plot(
    active_k,
    np.abs(H_mean[active_idx]),
    marker="o",
    markersize=3
)

plt.xlabel("Subcarrier index k")
plt.ylabel("|H[k]|")

plt.title(
    "Week 06 - Estimated Channel Magnitude\n"
    "Channel estimate obtained from the two Long Training Symbols"
)

plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    "week06_channel_estimate.png",
    dpi=250,
    bbox_inches="tight"
)

plt.show()

# Figure 2: constellation before and after equalization
fig, axes = plt.subplots(1, 2, figsize=(12, 6))

datasets = [
    (
        before_norm,
        f"Before LS channel equalization\n"
        f"EVM = {evm_before:.3f}"
    ),
    (
        after_norm,
        f"After LS channel equalization\n"
        f"EVM = {evm_after:.3f}"
    )
]

for ax, (data, title) in zip(axes, datasets):

    ax.hist2d(
        data.real,
        data.imag,
        bins=120,
        range=[[-2, 2], [-2, 2]],
        norm=LogNorm()
    )

    ax.axhline(0, linewidth=0.8)
    ax.axvline(0, linewidth=0.8)

    ax.set_xlim(-2, 2)
    ax.set_ylim(-2, 2)

    ax.set_aspect("equal")

    ax.set_xlabel("In-phase (I)")
    ax.set_ylabel("Quadrature (Q)")

    ax.set_title(title)

    ax.grid(alpha=0.2)

fig.suptitle(
    "Week 06 - Channel Equalization\n"
    "DATA constellation before and after LS channel correction",
    fontsize=14
)

parameter_text = (
    "Input: Sample1_20MHz_Channel36.bin   |   "
    "Sample rate: 20 MHz   |   Channel: 36\n"
    "Channel estimate: two Long Training Symbols   |   "
    f"Accepted frames: {n_frames}   |   "
    f"EVM improvement: {improvement:.1f}%"
)

fig.text(
    0.5,
    0.02,
    parameter_text,
    ha="center",
    va="bottom",
    fontsize=9
)

plt.tight_layout(
    rect=[0, 0.10, 1, 0.91]
)

plt.savefig(
    "week06_channel_equalization.png",
    dpi=250,
    bbox_inches="tight"
)

plt.show()