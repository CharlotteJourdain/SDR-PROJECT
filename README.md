# IEEE 802.11 OFDM Receiver – SDR Project

This repository contains our **Digital Communications SDR Project** on the study and implementation of an IEEE 802.11a/g OFDM receiver using **GNU Radio**.

The project is based mainly on the receiver architecture presented in:

> B. Bloessl, M. Segata, C. Sommer and F. Dressler,  
> *An IEEE 802.11a/g/p OFDM Receiver for GNU Radio*, SRIF 2013.

The receiver was studied progressively, from frame detection to complete MAC-frame decoding. Each stage was investigated using GNU Radio, recorded I/Q signals and complementary Python experiments.

The final receiver was also tested **over the air with an ADALM-Pluto SDR**, successfully decoding real IEEE 802.11 frames at **5.18 GHz**.

---

## Receiver Architecture

The complete receiver follows the processing chain:

```text
Received I/Q samples
        ↓
Frame Detection
        ↓
WiFi Sync Short
        ↓
WiFi Sync Long
        ↓
OFDM Symbol Alignment
        ↓
64-point FFT
        ↓
Phase Correction
        ↓
Channel Equalization
        ↓
SIGNAL Information
        ↓
Payload Decoding
        ↓
MAC Parsing
        ↓
Wireshark
```

The different stages of this chain were studied progressively during the eight weeks of the project.

---

## Project Organization

The project is divided into eight main stages:

| Week | Topic |
|---|---|
| Week 1 | Frame Detection |
| Week 2 | OFDM Sync Short |
| Week 3 | OFDM Sync Long |
| Week 4 | Symbol Alignment |
| Week 5 | Phase Offset Correction |
| Week 6 | OFDM Equalization and SIGNAL Field |
| Week 7 | Payload Decoding |
| Week 8 | Complete Receiver and Interoperability |

Detailed explanations, experiments, figures and results for each stage are available in the **GitHub Wiki** of this repository.

The repository contains the GNU Radio flowgraphs, generated Python files, analysis scripts and figures used during the project.

---

## Main Receiver Parameters

The reference configuration used throughout most of the project is:

| Parameter | Value |
|---|---:|
| Sample rate | 20 MS/s |
| FFT size | 64 |
| Short-training delay | 16 samples |
| Correlation window | 48 samples |
| Sync Short threshold | 0.56 |
| Minimum plateau | 2 |
| Sync Long length | 320 samples |

Several of these parameters were also varied experimentally to study their influence on receiver performance.

---

## Main Experiments

### Frame Detection and Synchronization

The first part of the project focused on detecting and synchronizing IEEE 802.11 OFDM frames.

Experiments included:

- analysis of the autocorrelation-based frame detector;
- variation of the Sync Short detection threshold;
- study of the correlation window;
- variation of the Sync Long synchronization delay;
- analysis of the Long Training Field;
- verification of OFDM symbol alignment.

---

### Frequency-Domain Processing

The following stages focused on the OFDM symbols after synchronization.

The main experiments included:

- 64-point FFT processing;
- pilot-based phase-offset correction;
- channel estimation using the Long Training Sequence;
- channel equalization;
- constellation visualization;
- EVM measurements.

For the phase-correction experiment, the measured EVM decreased from:

```text
0.136 → 0.115
```

For the channel-equalization experiment, the measured EVM decreased from:

```text
0.9033 → 0.1949
```

These results provided quantitative confirmation of the improvement visible in the constellation diagrams.

---

### Payload Decoding

The payload-decoding stage was studied through:

- constellation demodulation;
- BPSK and QPSK deinterleaving;
- modulation and coding parameters;
- convolutional decoding and puncturing;
- scrambling and descrambling;
- MAC-frame reconstruction.

Controlled experiments were used to reproduce some of these operations independently and understand their role inside the complete receiver.

---

## Over-the-Air Reception

The final receiver was tested using an **ADALM-Pluto SDR** instead of a prerecorded File Source.

The main OTA configuration was:

```text
Center frequency : 5.18 GHz
Sample rate      : 20 MS/s
RF bandwidth     : 20 MHz
RX gain          : 40 dB
Threshold        : 0.56
Window size      : 48 samples
Minimum plateau  : 2
```

The complete OTA chain was:

```text
ADALM-Pluto
      ↓
Frame Detection
      ↓
WiFi Sync Short
      ↓
WiFi Sync Long
      ↓
Stream to Vector
      ↓
64-point FFT
      ↓
WiFi Frame Equalizer
      ↓
WiFi Decode MAC
      ↓
WiFi Parse MAC
      ↓
Wireshark Connector
```

Real IEEE 802.11 frames were successfully decoded.

One example was a Beacon frame containing:

```text
Subtype: Beacon
SSID: Vodafone-AC73F7
```

The decoded frames were exported to PCAP and inspected in Wireshark.

Observed MAC frame types included:

- Beacon;
- ACK;
- RTS;
- Block ACK.

This experiment provides end-to-end validation of the receiver from **RF acquisition to MAC-frame decoding**.

---

## Parameter Validation

Two parameters were also tested using the complete OTA receiver.

### Pluto RX Gain

The Pluto RX gain was varied from **0 to 60 dB**, using 30-second acquisitions.

| RX Gain | Vodafone Beacons / 30 s |
|---:|---:|
| 0 dB | 0 |
| 10 dB | 2 |
| 20 dB | 41 |
| 30 dB | 47 |
| 40 dB | **48** |
| 50 dB | 41 |
| 60 dB | 37 |

The best measured region was approximately **30–40 dB** under our experimental conditions.

### Correlation Window

The correlation window was also tested with the OTA receiver.

| Window size | Vodafone Beacons / 30 s |
|---:|---:|
| 16 | 0 |
| 32 | 44 |
| 48 | **52** |
| 64 | 36 |
| 80 | 48 |

Among the tested values, a window of **48 samples** produced the highest number of decoded Beacons from the selected access point.

Detailed protocols and interpretations are available in the Wiki.

---

## Main Results

| Stage | Result |
|---|---|
| Sync Short | Threshold influence experimentally studied |
| Sync Long | Synchronization-delay influence demonstrated |
| Symbol alignment | LTF correlation peaks separated by 64 samples |
| Phase correction | EVM: 0.136 → 0.115 |
| Channel equalization | EVM: 0.9033 → 0.1949 |
| Deinterleaving | BPSK and QPSK mappings reproduced |
| Descrambling | Original sequence recovered in controlled test |
| OTA reception | Real Wi-Fi frames decoded at 5.18 GHz |
| MAC parsing | Real Beacon SSID successfully recovered |
| Wireshark | Decoded IEEE 802.11 frames inspected |
| RX gain | Best measured region around 30–40 dB |
| Window size | Best tested value: 48 samples |

---

## Documentation

The **GitHub Wiki** contains the complete project documentation.

Each weekly page includes:

- theoretical background;
- explanation of the corresponding GNU Radio blocks;
- experimental methodology;
- figures and screenshots;
- measured results;
- interpretation and conclusions.

The Wiki should therefore be used as the main technical documentation of the project, while this README provides an overview of the repository and final receiver.

---

## Use of Artificial Intelligence

Artificial Intelligence was used as a **support tool** during the project, mainly for:

- brainstorming and discussion;
- occasional coding and debugging assistance;
- improving the English, clarity and structure of the documentation.

The main AI tool used was **ChatGPT by OpenAI**.

The implementation, experiments and experimental results presented in this project come from our work with GNU Radio, the provided recordings and the ADALM-Pluto SDR.

---

## References

1. B. Bloessl, M. Segata, C. Sommer and F. Dressler, *An IEEE 802.11a/g/p OFDM Receiver for GNU Radio*, SRIF 2013.
2. Ana Aguiar, *Digital Communications – SDR Project – Guide to Work through the 802.11a Receiver Article*.
3. IEEE 802.11 standard – OFDM physical layer.
4. `gr-ieee802-11` GNU Radio receiver implementation.
