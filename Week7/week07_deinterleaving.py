import numpy as np
import matplotlib.pyplot as plt


def deinterleaving_mapping(n_bpsc, n_cbps):
    s = max(n_bpsc // 2, 1)

    mapping = np.zeros(n_cbps, dtype=int)

    for j in range(n_cbps):

        i = (
            s * (j // s)
            + (j + int(np.floor(16 * j / n_cbps))) % s
        )

        k = (
            16 * i
            - (n_cbps - 1) * int(np.floor(16 * i / n_cbps))
        )

        mapping[j] = k

    return mapping


configs = {
    "BPSK 1/2": {"n_bpsc": 1, "n_cbps": 48, "n_dbps": 24},
    "BPSK 3/4": {"n_bpsc": 1, "n_cbps": 48, "n_dbps": 36},
    "QPSK 1/2": {"n_bpsc": 2, "n_cbps": 96, "n_dbps": 48},
    "QPSK 3/4": {"n_bpsc": 2, "n_cbps": 96, "n_dbps": 72},
}


mappings = {}

print("IEEE 802.11 De-interleaving experiment\n")

for name, cfg in configs.items():

    mapping = deinterleaving_mapping(
        cfg["n_bpsc"],
        cfg["n_cbps"]
    )

    mappings[name] = mapping

    print(name)
    print("  Bits per subcarrier:", cfg["n_bpsc"])
    print("  Coded bits per OFDM symbol:", cfg["n_cbps"])
    print("  Data bits per OFDM symbol:", cfg["n_dbps"])
    print("  Unique positions:", len(np.unique(mapping)))
    print()


print("Mapping comparison")
print(
    "BPSK 1/2 = BPSK 3/4:",
    np.array_equal(
        mappings["BPSK 1/2"],
        mappings["BPSK 3/4"]
    )
)

print(
    "QPSK 1/2 = QPSK 3/4:",
    np.array_equal(
        mappings["QPSK 1/2"],
        mappings["QPSK 3/4"]
    )
)


# Figure 1 - BPSK

x = np.arange(48)
y = mappings["BPSK 1/2"]

plt.figure(figsize=(10, 5))
plt.plot(x, y, marker="o", linewidth=1)

plt.xlabel("Received bit position")
plt.ylabel("Position after de-interleaving")
plt.title("IEEE 802.11 De-interleaving Mapping - BPSK")
plt.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("week07_deinterleaving_bpsk.png", dpi=200)
plt.close()


# Figure 2 - QPSK

x = np.arange(96)
y = mappings["QPSK 1/2"]

plt.figure(figsize=(10, 5))
plt.plot(x, y, marker="o", markersize=4, linewidth=1)

plt.xlabel("Received bit position")
plt.ylabel("Position after de-interleaving")
plt.title("IEEE 802.11 De-interleaving Mapping - QPSK")
plt.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("week07_deinterleaving_qpsk.png", dpi=200)
plt.close()


# Figure 3 - MCS comparison

names = list(configs.keys())
coded_bits = [configs[name]["n_cbps"] for name in names]
data_bits = [configs[name]["n_dbps"] for name in names]

x = np.arange(len(names))
width = 0.35

plt.figure(figsize=(9, 5))

plt.bar(
    x - width / 2,
    coded_bits,
    width,
    label="Coded bits per OFDM symbol"
)

plt.bar(
    x + width / 2,
    data_bits,
    width,
    label="Useful data bits per OFDM symbol"
)

plt.xticks(x, names)
plt.ylabel("Number of bits")
plt.title("Comparison of Supported Modulation and Coding Schemes")
plt.legend()
plt.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig("week07_mcs_comparison.png", dpi=200)
plt.close()


print("\nFigures saved:")
print("week07_deinterleaving_bpsk.png")
print("week07_deinterleaving_qpsk.png")
print("week07_mcs_comparison.png")
