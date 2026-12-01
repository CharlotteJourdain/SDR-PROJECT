import numpy as np
import matplotlib.pyplot as plt


def scramble(bits, initial_state):
    state = initial_state
    scrambled = np.zeros(len(bits), dtype=int)

    for i, bit in enumerate(bits):
        feedback = int(bool(state & 64)) ^ int(bool(state & 8))
        scrambled[i] = feedback ^ bit
        state = ((state << 1) & 0x7e) | feedback

    return scrambled


def receiver_descramble(scrambled):
    # Recover the state from the first 7 scrambled SERVICE bits
    state = 0

    for i in range(7):
        if scrambled[i]:
            state |= 1 << (6 - i)

    recovered_state = state

    recovered = np.zeros(len(scrambled), dtype=int)

    # The first SERVICE bits are known to be zero
    recovered[:7] = 0

    # Same operation as Decode MAC
    for i in range(7, len(scrambled)):
        feedback = int(bool(state & 64)) ^ int(bool(state & 8))
        recovered[i] = feedback ^ scrambled[i]
        state = ((state << 1) & 0x7e) | feedback

    return recovered, recovered_state


# 16 SERVICE bits are zero
service = np.zeros(16, dtype=int)

# Example payload bits, fixed for reproducibility
payload = np.array([
    1, 0, 1, 1, 0, 0, 1, 0,
    1, 1, 1, 0, 0, 1, 0, 1,
    0, 1, 0, 0, 1, 1, 0, 1,
    1, 0, 0, 1, 0, 1, 1, 0,
    0, 1, 1, 1, 0, 0, 1, 1,
    1, 0, 1, 0, 0, 1, 1, 0
])

original = np.concatenate((service, payload))

# Non-zero 7-bit transmitter state
initial_state = 93

scrambled = scramble(original, initial_state)
recovered, recovered_state = receiver_descramble(scrambled)

print("Initial transmitter state:", initial_state)
print(
    "First 7 scrambled SERVICE bits:",
    "".join(map(str, scrambled[:7]))
)
print("State recovered by receiver:", recovered_state)
print("Original and recovered sequences identical:",
      np.array_equal(original, recovered))

errors = np.sum(original != recovered)
print("Bit errors after descrambling:", errors)


# Figure
data = np.vstack((original, scrambled, recovered))

plt.figure(figsize=(12, 4))
plt.imshow(data, aspect="auto", interpolation="nearest")

plt.yticks(
    [0, 1, 2],
    ["Original bits", "Scrambled bits", "Recovered bits"]
)

plt.xlabel("Bit position")
plt.title("IEEE 802.11 Scrambling and Descrambling Verification")

plt.axvline(
    6.5,
    linestyle="--",
    linewidth=1,
    label="First 7 SERVICE bits"
)

plt.legend()
plt.tight_layout()

plt.savefig("week07_descrambling.png", dpi=200)
plt.show()
