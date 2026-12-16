# UCIe chiplet interconnect: specification and state-of-the-art summary

Last updated: 2026-12-14. Prepared as an onboarding note for colleagues who need to get familiar with the UCIe die-to-die specification and with the published transceiver work.

## How to read this note

- **Scope.** Part 1 fixes the vocabulary. Part 2 summarizes the electrical and clocking parameters of the specification. Part 3 summarizes the published designs. Part 4 lists the reference channels reported in the specification and in the papers.
- **Spec revision.** The specification numbers were read from screen captures of tables 5-2, 5-4 and 5-7, and the revision number does not appear in the captures. Some papers cite Rev. 3.0. Check every number against the revision you work with before using it.
- **Paper data.** The numbers come from the texts and figures of the papers listed in Part 5. A value marked *TBC* (to be confirmed) was not found in the text that was read. A value marked *from a figure* was read off a plot and is approximate.
- **Not comparable one to one.** The designs differ in node, data rate, package, channel and test condition. Use the tables for orientation, not as a ranking.

---

## 1. Definitions

### 1.1 What UCIe is

UCIe (Universal Chiplet Interconnect Express) is an open standard for connecting chiplets inside one package. It defines three layers:

1. **Protocol layer**: PCIe, CXL, or a vendor-specific mode.
2. **Die-to-die (D2D) adapter**: CRC, retry and link-state negotiation.
3. **PHY**: the electrical layer that carries the bits across the package.

The specification reaches 32 GT/s per lane with NRZ signaling (one bit per unit interval) and a forwarded clock. Several of the papers reviewed here go beyond 32 Gb/s per lane (up to 56 Gb/s), but those are UCIe-compatible extensions rather than the base speed grades.

### 1.2 Package types

UCIe has two package families that differ in distance, channel loss and therefore in how the TX and RX are built. A third variant, UCIe-3D (vertical stacking), is out of scope here.

| Aspect | Advanced (UCIe-A) | Standard (UCIe-S) |
| --- | --- | --- |
| Technology | 2.5D: silicon interposer or bridge | Organic substrate |
| Data lanes per module | 64 | 16 |
| Bump pitch seen in the published designs | 45 µm | 110 to 130 µm |
| Channel length | up to 2 mm (the papers report 1.4 to 3 mm) | up to 25 mm (the papers report 10 to 30 mm) |
| RX termination | None: the RX is a capacitive load | 50 Ω, programmable or adjustable when the channel is long |
| TX impedance | About 25 Ω | About 30 Ω |
| Pad capacitance (TX / RX) | 250 fF / 200 fF | 125 fF per end at 32 GT/s |
| Typical loss | Low: little equalization needed | High: needs TX FFE and RX peaking |

### 1.3 The VTF

The VTF (voltage transfer function) is the ratio $V_r(f) / V_s(f)$ between the voltage at the RX and the voltage of the TX source. The specification (section 5.7.1, figure 5-16) does not judge the channel by its S21 in a 50 Ω system. It places the channel between the real TX ($R_{tx}$ and $C_{tx}$) and the real RX ($C_{rx}$, and $R_{rx}$ when terminated), and limits the VTF at the Nyquist frequency. In this way the pad capacitance counts inside the loss budget. The numerical limits per data rate and package are in the specification table and are not reproduced in this note.

To compute it, the channel is described by its ABCD matrix ($D = A$ for a symmetric line) and the RX load by $Y_L = j\omega C_{rx} + 1/R_{rx}$. Chaining $R_{tx}$, $C_{tx}$, the channel and the load gives:

$$
VTF(f) = \frac{V_r}{V_s} = \frac{1}{(A + B\,Y_L)\,(1 + j\omega R_{tx} C_{tx}) + R_{tx}\,(C + D\,Y_L)}
$$

For a line with per-meter R, L, C, G, the characteristic impedance is $Z_c = \sqrt{(R + j\omega L) / (G + j\omega C)}$ and the propagation constant is $\gamma = \sqrt{(R + j\omega L)(G + j\omega C)}$. For length $\ell$: $A = \cosh(\gamma\ell)$, $B = Z_c \sinh(\gamma\ell)$, $C = \sinh(\gamma\ell) / Z_c$.

**DC check by hand.** No current flows through the capacitors at DC.

- *Advanced package*: the RX is unterminated and draws no current, so $V_r = V_s$ and the VTF is 1 (0 dB).
- *Standard package*: the divider is $R_{rx} / (R_{tx} + R_{ch} + R_{rx})$. With $R_{tx} = 30\ \Omega$, $R_{rx} = 50\ \Omega$ and a negligible channel resistance, $50 / 80 = 0.625$, about −4.1 dB.

### 1.4 Blocks of a link

A UCIe link connects two chiplets through one or more modules.

| Block | Where | What it does |
| --- | --- | --- |
| Data lane | TX → channel → RX | Carries one bit per unit interval (UI) over one TX–channel–RX path. |
| Module | Link | Group of data lanes with their clock, valid and track lanes: 64 in advanced, 16 in standard. |
| Clock lane | TX → RX | Forwards the TX clock; the RX uses it to sample the data. |
| Valid lane | TX → RX | Marks the cycles that carry valid data; allows clock gating. |
| Track lane | TX → RX | Carries a clock-like pattern so the RX can follow the phase drift of the data. |
| Return channel | RX → TX | Sends the training results back to the TX (the sideband in the specification). |
| PRBS generator and serializer | TX | Produces the test sequence and serializes it. |
| Driver | TX | Drives the channel; the published designs use source-series terminated (SST) voltage-mode drivers, often with segmented slices that also build the FFE. |
| PLL / DLL | TX | Generates the link clock (some designs take an external clock instead). |
| PI (phase interpolator) | TX, sometimes RX | Shifts the clock phase for training and deskew. |
| DCC (duty-cycle corrector) | TX and RX | Corrects the clock duty cycle. |
| Per-lane deskew | TX and/or RX | Adjusts the delay of each lane to align phases between lanes. |
| RX front end | RX | Amplifier, CTLE or peaking stage that compensates channel loss. |
| Samplers and Vref DAC | RX | Decide each bit; the Vref DAC sets the threshold. |
| PRBS checkers and counters | RX | Count errors to measure BER and feed the training. |
| Calibration FSM | Link | Runs the phase and Vref training. |

### 1.5 Basic terms

| Term | Meaning |
| --- | --- |
| UI | Unit interval: the duration of one bit, 31.25 ps at 32 GT/s. |
| GT/s and Gb/s | With NRZ (one bit per UI) they coincide. GT/s is used for the specification speed grade and Gb/s for per-lane data rate in the papers. |
| Nyquist | Half the data rate: 16 GHz at 32 GT/s. Channel loss is judged at this frequency. |
| IL, RL and VTF | Insertion loss and return loss of the channel in a 50 Ω system, and the VTF with the real TX and RX. The VTF sets the UCIe limit. |
| ISI | Inter-symbol interference: the tail of previous bits that closes the eye. |
| Crosstalk (XT) | Coupling from neighboring lanes. The specification measures it with 19 aggressors. |
| WCEH | Worst-case eye height: what remains of the eye after ISI, without noise, with the worst bit pattern. |
| DJ and RJ | Deterministic (bounded) and random (Gaussian) jitter; they set the eye width. |
| pJ/b and Tb/s/mm | Energy per bit and bandwidth density per millimeter of die edge. |
| Half-rate / quarter-rate | The forwarded clock runs at half or a quarter of the data rate. |
| Matched delay | The data and the forwarded clock go through equal delays, so common delay variation cancels at the sampler. |
| SST | Source-series terminated: a voltage-mode driver whose output impedance is part of the termination. |
| FFE | Feed-forward equalizer in the TX (pre- and post-cursor taps). |
| CTLE | Continuous-time linear equalizer in the RX: gain that rises with frequency (peaking). |
| DFE | Decision-feedback equalizer: subtracts the ISI of already decided bits. |
| DCD, DCC | Duty-cycle distortion and its correction. |
| QEC | Quadrature error correction of the clock phases. |
| DLL | Delay-locked loop, used to generate several clock phases. |
| GRS | Ground-referenced signaling (NVIDIA single-ended links). |
| aLSI and ETT | Active local silicon interconnect and edge-triggered transceiver (TSMC, ISSCC 2026). |
| RCD | Reflection-cancellation driver (Samsung, ISSCC 2023). |
| Cherry-Hooper | A wide-bandwidth amplifier topology used in the Intel RX front ends. |

---

## 2. Specification parameters

All values in this part are given in UI at 32 GT/s unless stated. They come from tables 5-2 (TX), 5-4 (RX) and 5-7 (forwarded clock) of the specification and from the papers cited. "Informative" means the table marks the parameter as informative, not normative.

### 2.1 Forwarded clock (table 5-7)

| Parameter | Value |
| --- | --- |
| Clock frequency at 32 GT/s, half-rate | 16 GHz |
| Phases | 90° and 270° |
| Deskew | Mandatory |

### 2.2 Clock architecture in the specification

- A PLL in the PHY and a DLL that generates the quadrature phases.
- Half-rate clock with phases at 90° and 270° from 4 to 16 GT/s. Optional quarter-rate with phases at 45° and 135° at 24 and 32 GT/s.
- Phase interpolator in the TX, as a fine phase adjustment after the DLL, together with a duty-cycle corrector (DCC).
- Deskew buffers in each RX data lane, within ±0.1 UI. They are required when the lane-to-lane skew exceeds ±0.12 UI.
- Matched delay: delay is added in the RX data path to equalize it with the clock path; the maximum difference is 0.1 UI up to the sampler.
- After training the clock sits 0.5 UI from the data. The track lane corrects the drift with temperature, and the valid lane allows clock gating in less than 1 ns.

### 2.3 Transmitter (table 5-2)

| Parameter | Value (UI) |
| --- | --- |
| Clock input rise/fall, min / typ / max (informative) | 0.1 / 0.22 / 0.25 |
| Data input rise/fall, typ (informative) | 0.35 |
| Differential clock overlap, max (informative) | 0.030 |
| Total jitter, BER 1E-15 / 1E-27, max | 0.096 / 0.113 pp |
| Deterministic jitter, max | 0.048 pp |
| Differential data/clock jitter, max | 0.060 pp |
| Duty-cycle error | ±0.02 |
| Lane-to-lane skew after correction | ±0.02 |
| Skew correction range, standard package | ±0.22 |
| Skew correction range, advanced package | ±0.15 |
| Clock-to-data training accuracy | ±0.07 |
| Phase adjustment step, max (informative) | 0.016 |

### 2.4 Receiver (table 5-4)

| Parameter | Value |
| --- | --- |
| Total differential data/clock jitter, max | 0.060 UI pp |
| Lane-to-lane skew above 16 GT/s | ±0.12 UI |
| Phase error (includes duty cycle and quadrature) | ±0.04 UI |
| Deskew step per lane, max (informative) | 0.016 UI |
| Output rise/fall, max (informative) | 0.1 UI |
| Voltage sensitivity | 40 mV (reported with 20 ps at 32 GT/s) |

### 2.5 Impedance and pad capacitance

| Parameter | Min | Typ | Max |
| --- | --- | --- | --- |
| Driver impedance, standard package (Ω) | 27 | 30 | 33 |
| Driver impedance, advanced package (Ω) | 22 | 25 | 28 |
| Terminated RX impedance (Ω) | 45 | 50 | 55 |

The impedance steps (0.5 Ω in the TX, 1 Ω in the RX) are informative.

| Reference speed | Standard package: limit per end | Advanced package: TX / RX |
| --- | --- | --- |
| 32 GT/s | 125 fF | 250 fF / 200 fF |
| 16 GT/s | 200 fF | no data found |
| 8 GT/s | 300 fF | no data found |

The standard limits are per end. The advanced limits come from tables 5-2 and 5-4. The spec does not state in the text that was read whether the pad limit includes the RX circuit capacitance, so the interpretation is left to the designer.

### 2.6 Eye mask, reference CTLE and swing

- **Eye mask** cited for 24 to 32 GT/s: 40 mV and 0.65 UI (Wu and Guo, 2025).
- **Reference CTLE**: it only attenuates at DC and keeps 0 dB at Nyquist. Up to 32 GT/s the maximum attenuation cited is 3 dB (Wu and Guo, 2025). A one-zero, two-pole model is proposed there for 48 and 64 GT/s.
- **TX swing**: minimum 0.4 V and maximum recommended 0.85 V (UCIe Consortium, Hot Chips 2023 tutorial).
- **VTF limits and reach per package type**: cited in the Keysight white paper (which cites UCIe 3.0). The limits themselves are in the specification table.

---

## 3. State of the art

Eleven designs were reviewed: four advanced-package, four standard-package, and three of other types (one active LSI and two NVIDIA GRS links). One of the advanced entries (Kozicki) is a TX driver only, evaluated by simulation. Paper IDs (R02, R03, ...) refer to Part 5.

### 3.1 Headline figures

| ID | Paper | Family | Package and channel | Node | Max Gb/s per lane | Lanes and pitch | pJ/b (link) | Tb/s/mm | Result type |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D01 | Lin et al. (TSMC and AMD), ISSCC 2025 (R02) | Advanced | UCIe-A on silicon bridge, 1.7 mm; 5 layers with grounds between signals | 3 nm | 32 | 64 lanes per module; 45 µm pitch | 0.6 | 10.5 | Silicon measured |
| D02 | Chen et al. (TSMC), ISSCC 2026 (R03) | Other | UCIe-like with active LSI (aLSI), 1.7 mm; the ETT transceivers sit inside the aLSI | 3 nm | 32 | 64 lanes (4 macros of 16); pitch below 45 µm | 0.36 | 10.5 per edge (12.35 Tb/s/mm² per area) | Silicon measured |
| D03 | Seong et al. (Samsung), ISSCC 2023 (R04) | Advanced | Silicon interposer, 3 mm (UCIe-like; whether it declares UCIe is TBC) | 4 nm | 32 | TBC | 0.5 (from a figure) | 8.0 | Silicon measured |
| D04 | Melek et al. (Cadence), JSSC 2026, UCIe-AP (R05) | Advanced | UCIe-A on CoWoS-S, about 1.4 mm | 3 nm | 16 | 64 TX and 64 RX lanes; 45 µm pitch | 0.29 | 5.27 | Silicon measured |
| D05 | Melek (JSSC 2026, UCIe-SP) and Vandersand (VLSI 2025), Cadence (R05, R06) | Standard | UCIe-S on organic 6-2-6 substrate, channels of 5, 15 and 25 mm | 3 nm | 16 | 16 lanes; 130 µm pitch | 0.52 | 0.448 | Silicon measured |
| D06 | Yook et al. (Samsung), A-SSCC 2025 (R07) | Standard | UCIe-S on substrate, 10 mm | 4 nm | 24 | 16 DQ plus 2-phase DQS, valid and track (20 lanes per TX); 110 µm pitch | 1.52 | 0.672 | Silicon measured |
| D07 | Liu et al. (Intel), CICC 2026 (R08) | Standard | UCIe-S on organic 5-2-5 substrate, 25 mm | 22 nm | 40 | 16 lanes; 112.65 µm pitch | 0.58 | 0.828 | Silicon measured |
| D08 | Mondal et al. (Intel), ISSCC 2026 (R09) | Standard | UCIe-S on organic 5-2-5 2-layer substrate, 30 mm | 22 nm | 56 | 16 lanes; 112.65 µm pitch | 1.2 | 1.24 | Silicon measured |
| D09 | Kozicki et al. (Cadence), DDECS 2026 (R10) | Advanced | UCIe-A, TX driver only, UCIe reference channel model | 28 nm FDSOI | 8 | Not applicable | TX only: 0.3203 (HV mode), 0.1933 (LV mode) | not reported | Simulation |
| D10 | Poulton et al. (NVIDIA), JSSC 2013 (R11) | Other | Ground-referenced single-ended link, not UCIe: 4.5 mm channel on organic substrate (6 mm total) | 28 nm | 20 | 16 data plus 2 clock per PHY; 22 µm traces at 66.7 µm pitch | 0.54 | not reported | Silicon measured |
| D11 | Poulton et al. (NVIDIA), JSSC 2019 (R12) | Other | GRS: in package at 10 mm, and package to package with 54 mm of PCB plus 13 mm traces at each end | 16 nm | 25 | 8 data plus 1 clock | 1.17 | not reported | Silicon measured |

Notes on specific entries:

- **D02**: the ETT consumes 0.07 pJ/b. It is not a pure advanced package.
- **D03**: the 0.5 pJ/b is read from a figure.
- **D05**: both papers describe the same chip. At 16 Gb/s and 25 mm the link runs terminated.
- **D06**: the text gives 0.51 UI and 0.43 UI extrapolated to BER 1e-15 for two rates, and it is not clear which belongs to which. Analog PHY latency is 2.3 ns or less.
- **D07**: efficiency is 0.58 pJ/b in the abstract and 0.57 in the text at 32 Gb/s; at 40 Gb/s it is 0.73 in the abstract and 0.78 in the text. The supply is 0.5 V.
- **D08**: the 1.2 pJ/b and 1.24 Tb/s/mm correspond to 48 Gb/s. At 56 Gb/s efficiency is 1.13 pJ/b and density 1.45 Tb/s/mm. The real loss of the 30 mm link is not in the text read.
- **D09**: TX pad of 40 fF and maximum Cout of 215 fF.
- **D10**: the paper estimates 300 Gb/s/mm per layer at 200 µm pitch. It is an antecedent of single-ended signaling in a package.
- **D11**: the abstract speaks of 26 mm in package and the results section of 13 mm per end. Without parallel termination in the TX the PCB link fails in four of its eight lanes.

Simple statistics from the same set (the average is over the entries that report pJ/b, with different rates and nodes, so it is only indicative):

| Family | Designs | Max Gb/s | Min pJ/b | Average pJ/b | Max Tb/s/mm |
| --- | --- | --- | --- | --- | --- |
| Advanced | 4 | 32 | 0.29 | 0.46 | 10.5 |
| Standard | 4 | 56 | 0.52 | 0.96 | 1.24 |
| Other | 3 | 32 | 0.36 | 0.69 | 10.5 |

### 3.2 Transmitter, receiver front end and equalization

| ID | TX | RX front end | Equalization | Reported eye |
| --- | --- | --- | --- | --- |
| D01 | SST, 25 Ω | Unterminated; inverter amplifier with peaking gain (RXAMP) | TX: 2-tap FFE with 1 UI taps. RX: peaking in the RXAMP | 19 ps (61 % UI) and 56 % height, 64 lanes at 32 Gb/s |
| D02 | Weak push-pull driver with a 1 UI pulse generator; the large swing is generated by the ETT | Single amplifier with 2-bit programmable peaking; no termination indicated | Edge pre-emphasis through the ETT AC coupling (Cac = 180 fF); 2-bit peaking in the RX | Measured: 20.46 ps (65 % UI) and 530 mV aggregated over 64 lanes. Simulated: 0.905 UI and 142 mV |
| D03 | Driver with reflection cancellation (RCD) | Unterminated; direct DFE | TX: RCD and EQ drivers. RX: direct DFE | 16 ps and 170 mV at 32 Gb/s (post-processed, with DFE). Eye of 0.28 UI with DFE and no RCD, about 0.53 UI with RCD and DFE (approximate) |
| D04 | 25 Ω; pad of about 200 fF | Always unterminated; pad of about 200 fF | Not reported in the text read (TBC) | 0.56 UI and 220 mV at 16 Gb/s |
| D05 | 30 Ω | Programmable 50 Ω termination, enabled depending on data rate and length | Not reported in the text read (TBC) | 25 mm at 16 Gb/s: 248 mV and 0.59 UI (HS); 132 mV and 0.54 UI (LS) |
| D06 | Segmented SST | Inverter with input high-pass filter; supports links with and without termination; replica bias | TX: 1-tap FFE. RX: high-frequency gain from the high-pass filter | 0.71 UI at 16 Gb/s and 0.43 UI at 24 Gb/s, BER below 1e-9 |
| D07 | N/N voltage-mode driver with a 1 UI pulse generator (charge pump); T-coil | Adjustable on-chip 50 Ω termination; T-coil; Cherry-Hooper inverter; quarter-rate samplers | TX: 1-tap post-cursor FFE of −0.12, off at 32 Gb/s and on at 40 Gb/s. No CTLE in the RX | 32 Gb/s: 0.52 UI at 1e-12 (0.47 UI at 1e-15). 40 Gb/s: 0.44 UI at 1e-12 (0.37 UI at 1e-15). Isolated TX eye: 148 mV and 0.66 UI |
| D08 | High-swing N/N driver with PMOS resistor; 1 UI pulse generator | Cherry-Hooper inverter; common-mode supply-noise rejection using the track signal; cascaded dual-tail latch; termination not stated (TBC) | TX: passive impedance-invariant CTLE (R1-C1 plus an R2-L2 branch). 1-tap FFE implemented but unused | 48 Gb/s: 0.26 UI at 1e-12 (0.15 UI at 1e-15). 56 Gb/s: 0.23 UI. Isolated TX at 56 Gb/s: 112 mV and 10 ps |
| D09 | NRZ with two pull-ups (PMOS and NMOS) and one NMOS pull-down; Rout below 30 Ω (max 24.2 Ω) | 200 fF RX load (the RX is not designed) | No EQ; duty-cycle calibration (DCC) | Deterministic jitter of 663 fs after calibration; 14.6 ps with 80 mVpp of supply noise |
| D10 | 8-segment ground-referenced charge pump (GRS) | Common-gate amplifier (gain 1.5) plus inverter (gain 5); adjustable Rterm; replica bias | No EQ needed on that channel; TX EQ possible in simulation | 0.3 UI margin (BER not given in the text) |
| D11 | GRS charge pump of about 140 Ω; adjustable parallel termination | Pseudo-differential common gate with active Gm-C inductor for peaking; T-coil; two inverters of about 14 dB | TX: edge-boost equalizer with AC coupling (+4.6 dB in package, +5.8 dB on PCB). RX: peaking of the active inductor | 10 mm: 30.7 ps (0.77 UI) at 1e-15. PCB: 16.6 ps (0.42 UI) at 1e-15 |

### 3.3 Trends by package type

| Aspect | Advanced (1.5 to 3 mm) | Standard (10 to 30 mm) |
| --- | --- | --- |
| RX termination | Unterminated (TSMC, Samsung, Cadence) | Adjustable or programmable 50 Ω (Cadence, Intel); Samsung supports links with and without termination |
| TX | 25 Ω SST; Samsung adds reflection cancellation | 30 Ω (Cadence); segmented SST (Samsung); N/N driver (Intel) |
| Equalization | TSMC: 2-tap FFE and an amplifier with peaking. Samsung: direct DFE | 1-tap FFE in Samsung and Intel (Intel does not use it at 32 and 48 Gb/s). Passive CTLE in the TX at 48 Gb/s (Intel) |
| Channel loss | −3.9 to −4.6 dB at 16 GHz with 32 Gb/s | −5.5 dB at 8 GHz with 16 Gb/s (5 to 25 mm); −8.77 dB at 16 GHz in the 25 mm specification reference |
| Reported efficiency | 0.29 to 0.6 pJ/b | 0.52 to 1.52 pJ/b |

Observations:

- With −4 to −5 dB of loss, the TSMC design pairs a TX FFE with RX peaking.
- Only one of the designs in the set (Samsung, ISSCC 2023) uses a DFE, and it is an advanced-package design with an unterminated RX.
- Intel (Liu and Mondal) shifts equalization to the TX (1-tap FFE, or a passive CTLE) and uses a Cherry-Hooper input stage in the RX.

### 3.4 Clock architecture and deskew

| Design | Clock source | Forwarded clock: phases and rate | PI location | Per-lane deskew | Training and tracking | Valid and track lanes |
| --- | --- | --- | --- | --- | --- | --- |
| Spec (R01) | PHY PLL; a DLL generates quadrature | Phases at 90° and 270° with half-rate for 4 to 16 GT/s; optional 45° and 135° with quarter-rate at 24 and 32 GT/s | TX, as fine phase adjustment after the DLL, with a DCC | Buffers in each RX data lane, within ±0.1 UI | After training the clock is 0.5 UI from the data; track corrects drift | Valid for clock gating in under 1 ns; track for drift |
| D01 Lin (TSMC and AMD) | PHY PLL (ACLK) and system PLL (LCLK) | Quarter-rate at 8 GHz: data at 0° and 90°, forwarded clock at 45° and 135° | TX: 12-phase DLL and 5-bit PI, one for data and one for the forwarded clock; 0.94° resolution | Deskew buffers in the clock of each RX lane | PI training, then per-lane deskew with BIST; in operation the TRK lane measures skew and adjusts the buffers | Track: yes. Dynamic clock gating with a clock generated by the data |
| D02 Chen (TSMC) | PLL; 12-phase DLL and 5-bit PI in the TX | Quarter-rate with quadrature phases at 8 GHz | TX 5-bit PI; final centering in the RX with a 6-bit phase shifter (1/64 UI) in the clock lane | 4-bit DCDL (6 ps) in each RX data lane; centering at 0.5 UI from 8 to 32 Gb/s | Phase-shifter sweep with a 2-bit mode that keeps one UI of sweep at any rate; common-mode calibration | Clock lane that follows and absorbs PVT variation of the amplifier |
| D03 Seong (Samsung) | Not described in the text read | DQS strobe per slice of 39 DQ, source-synchronous | No TX PI: the phase is trained by shifting the reset of the dividers (one-cycle FIFO). PI only in the RX, for the fine delay of the global deskew | Local per bit and global per slice in the RX; the global one uses a coarse NAND line and a fine PI line, which saves power at low rates | A DQ with periodic calibration aligns the clock to the data edge and tracks voltage and temperature drift | No valid or track lanes; DQS and a calibration DQ |
| D06 Yook (Samsung) | Half-rate GCLK from the PLL, distributed to all TX lanes | Two-phase DQS in the TX; four quarter-rate phases in the RX, from an I/Q divider | TX: the GCLK PI moves the DQS to the center of the data | TBC | EOT and PLD manage clock gating in idle | Valid and track, with 20 lanes per module |
| D04 and D05 Melek and Vandersand (Cadence) | Wide-band ring PLL with 100 MHz reference | Complementary forwarded clock; single-ended CMOS tree at 8 GHz | Two global PIs in the TX: DPI for data and CPI for the clock | In the TX in the clock of each lane (±0.1 UI advanced, ±0.14 UI standard, 1.25 ps step) and in the RX as data delay | BER sweep of the PI codes, average global code and per-lane fine adjustment; background DCD loop. No TX FIFO: PI and phase detector align the clock with LCLK | Complementary clock lanes, valid, track and redundant lanes |
| D07 Liu (Intel) | No integrated PLL: external half-rate clock divided into quadrature | Quarter-rate with quadrature phases; resonant clocking at 6 GHz or more | Two 8-bit PIs in the TX: one for the 16 data lanes, one for the forwarded clock | Per lane in the TX (first pre-driver) and in the RX (local clock deskew); compensates 6 ps between lane groups | PI characterized with on-chip calibrators and a phase-spacing detector based on code density | Track and valid |
| D08 Mondal (Intel) | No integrated PLL: external clock; a coupled-resonator quad hybrid generates quadrature | Quarter-rate with quadrature phases; resonant clocking | Two 8-bit PIs in the TX (data and forwarded clock) and a sub-UI PI per lane | Per lane in the TX with a sub-UI PI (±0.5 UI, lead or lag version depending on distance to the edge) and in the RX | TBC | Track (supply-noise rejection in the RX) and valid |
| D10 Poulton (NVIDIA, 2013) | Free-running 20 GHz LC oscillator, no PLL | Pseudo-differential forwarded clock, delayed 90° from the data | Two identical phase rotators in a central clock module: txclk (data) and rxfclk (forwarded clock) | None: matched traces | No CDR | None |
| D11 Poulton (NVIDIA, 2019) | PLL with 25 GHz CMOS oscillator and 1.56 GHz reference | Forwarded clock in quadrature (Iclk and Qclk at 12.5 GHz) | Not used in the link; the PI is for characterization only | None | No CDR | None |

Common points:

- Most designs share a forwarded clock with matched delay, a phase-control element in the TX (PI) and per-lane deskew. Samsung (Seong) is the main exception: strobe-based, no TX PI.
- At 32 Gb/s and above almost all move to quarter-rate clocking.
- Intel (Liu and Mondal) does not integrate a PLL and uses 8-bit PIs. TSMC uses a 12-phase DLL with a 5-bit PI. Cadence uses two global PIs with per-lane deskew in the TX and the RX.
- Most designs sweep the PI by BER, fine-tune per lane, and follow drift with a track lane (TSMC, Cadence) or with a calibration DQ (Samsung).
- TSMC reports a data-to-clock delay difference of 0.2 ps (11.3 ps against 11.5 ps); the specification asks for 0.1 UI at most up to the sampler.

### 3.5 Clock-path circuits (deskew, duty cycle, phase interpolator)

| Design | Per-lane deskew | DCC or DCD | PI |
| --- | --- | --- | --- |
| Spec (R01) | Two CMOS buffers with strength control in each RX data lane | DCC in the TX after the DLL; circuit not described | Fine phase adjustment after the DLL; circuit not described |
| D01 Lin (TSMC and AMD) | DCDL plus inverter chains in the RX data lane to match the clock-tree delay; deskew buffers in the clock | Analog DCC and QEC under an FSM with chopping to cancel offset; duty-cycle error below 0.3 % and 330 fs of phase. In the RX the DCC and QEC are digital | 5-bit inverter-based PI after a 12-stage inverter DLL; in the DLL the coarse step changes inverter strength and the fine step switches capacitors monotonically. INL 1.06 LSB, DNL 0.37 LSB |
| D02 Chen (TSMC) | 4-bit DCDL (6 ps) in each data lane and a 6-bit phase shifter (1/64 UI) in the clock lane; circuit type not detailed | DCC with control voltage Vctrl and adaptive bleeding-current compensation, with resistors of a few kilohms; single-to-differential converter with 50 % output duty | 5-bit PI designed together with the 12-stage inverter line (coarse by inverter strength, fine by capacitors); maximum phase error of 1.6° between the 12 phases |
| D03 Seong (Samsung) | Local per bit in the DQ and global per slice in the DQS; the global one uses coarse NAND delay lines and fine PI-based lines | Digital calibration of duty-cycle distortion; circuit not described | PI only in the fine delay of the global RX deskew; circuit not described |
| D06 Yook (Samsung) | TBC | TBC | GCLK PI in the TX to center the DQS; circuit not described |
| D04 and D05 Cadence | Programmable delay block in the RX that acts as a replica of the data delay; in the TX per-lane clock deskew with 1.25 ps step. The circuit points to a reference that was not read | TX: per-lane RC filter and comparator that detect duty cycle, digital FSM and a DCD code to a per-lane correction circuit. RX: global detection and correction. Repeated in the background | Two global PIs (DPI and CPI) in the TX; circuit not described |
| D07 Liu (Intel) | TX: in the first pre-driver, adjusting driver strength and capacitive load; it creates no ISI because the 1 UI pulse is surrounded by zeros. RX: local clock deskew, no detail | Buffers with delay and edge-rate control, in global and local distribution; an on-chip detector measures DCD and QED | 8-bit PIs; circuit not described |
| D08 Mondal (Intel) | Per-lane sub-UI PI in the TX, instead of inverter delay lines; lead version for inner lanes and lag for outer lanes; ±0.5 UI | TBC | Global 8-bit PIs; the sub-UI PI sets its interpolation strength at half of a value that the text read does not complete |
| D09 Kozicki (Cadence) | Not applicable (TX only) | Actuator that changes rise and fall edge rates in opposite directions, with a calibration code centered over PVT | Not applicable |
| D10 and D11 Poulton (NVIDIA) | None; matched traces | 2019: the duty factor is adjusted with the relative P and N sizes of the delay stages | 2013: identical phase rotators for data and forwarded clock, like those of an earlier reference; 2019: no PI in the link |

### 3.6 Open items in the published data

- The papers do not report equalization for D04 and D05 in the text read, and the VTF of the channel is not in the text for D07 and D08.
- Termination of the D02 and D08 receivers is not stated.
- Crosstalk is not stated for D06, D07 and D08.
- Per-lane deskew and training details for D06 and D08 are not in the text read.
- Several figures are read from plots (the efficiency of D03, the eye of D03).

---

## 4. Reference channels in the specification and the papers

Channels are listed as the papers and the specification report them. "Loss" is the insertion loss or the VTF, as noted in the designs table. XT is crosstalk. A "bound" means the paper gives an upper limit for XT, not a measured value.

| ID | Channel | Family | Ref | Length (mm) | Gb/s | TX and pad | RX and pad | Loss (dB) | at f (GHz) | XT (dB) | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | Specification standard reference | Standard | R01 | 25 | 32 | 30 Ω, 125 fF | 50 Ω, 125 fF | −8.77 | 16 | −31.3 | Eye of 65 % UI or more at 40 mV with 2 dB of TX de-emphasis. |
| C02 | Specification advanced reference | Advanced | R01 | 1.5 | 16 | 25 Ω, 250 fF | Unterminated, 200 fF | −2.73 | 8 | −24.3 | In the figure: −7.62 dB at 16 GHz and XT of −28.3 dB at 16 GHz. Eye above 80 % UI at 40 mV without EQ. |
| C03 | Lin, ISSCC 2025 (silicon bridge) | Advanced | R02 | 1.7 | 32 | 25 Ω SST | Unterminated | −4.6 | 16 | −32.5 | XT is a bound (below −32.5 dB). |
| C04 | Chen, ISSCC 2026 (aLSI) | Other | R03 | 1.7 | 32 | Not stated | Not stated | −2.85 | 16 | −38.5 | Flat from DC to 16 GHz. XT is a bound. |
| C05 | Seong, ISSCC 2023 (interposer) | Advanced | R04 | 3.0 | 32 | With RCD | Unterminated | −3.9 | 16 | −29.3 | The IL curve starts near −2 dB at low frequency. |
| C06 | Melek, JSSC 2026 (UCIe-AP) | Advanced | R05 | 1.4 | 16 | 25 Ω, about 200 fF | Unterminated, about 200 fF | −3.92 | 8 | −23.95 | Worst-case channel, about 1.4 mm. |
| C07 | Melek and Vandersand (UCIe-SP, 25 mm) | Standard | R05, R06 | 25 | 16 | 30 Ω | Programmable 50 Ω | −5.5 | 8 | −28.91 | Channels of 5 and 15 mm also exist, with a similar VTF at 8 GHz. |
| C08 | Yook, A-SSCC 2025 (substrate) | Standard | R07 | 10 | 24 | SST | Inverter, with or without termination | −2.1 | 12 | not reported | 12 GHz is the Nyquist of 24 Gb/s. |
| C09 | Liu, CICC 2026 | Standard | R08 | 25 | 32 | N/N driver, T-coil | Adjustable 50 Ω, T-coil | not in the text | not in the text | not reported | The VTF is not in the text. The isolated TX eye is 148 mV and 0.66 UI with a channel of comparable loss. |
| C10 | Mondal, ISSCC 2026 | Standard | R09 | 30 | 56 | N/N driver and passive CTLE | Not stated | −5.5 | 28 | not reported | Loss of the emulated channel (10 mm, probe and cable) for the isolated TX, comparable to the 30 mm link. 28 GHz is the Nyquist of 56 Gb/s. |
| C11 | Poulton, JSSC 2013 | Other | R11 | 4.5 | 20 | GRS | Adjustable Rterm | −1.0 | 10 | −28 | XT is a bound (at least 28 dB below the signal). |
| C12 | Poulton, JSSC 2019 (in package) | Other | R12 | 10 | 25 | GRS, about 140 Ω | Common gate | −4.0 | 12.5 | not reported | PSFEXT 38.5 dB below the IL at Nyquist. |
| C13 | Poulton, JSSC 2019 (package to package) | Other | R12 | 80 | 25 | GRS, with parallel termination | Common gate | −8.5 | 12.5 | not reported | 54 mm of PCB plus package traces (13 mm per end in the results section). PSFEXT 23.1 dB below the IL. |

How to use these channels:

- **Specification references (C01, C02)** are the ones the UCIe VTF limits are defined for. They set the ceiling for loss, pad capacitance and TX/RX impedance in each package.
- **Advanced published channels (C03 to C06)** cluster at −3.9 to −4.6 dB at 16 GHz for 32 Gb/s, and −3.92 dB at 8 GHz for 16 Gb/s. The TSMC active-LSI channel (C04) is a low-loss outlier at −2.85 dB.
- **Standard published channels (C07 to C10)** are given at the Nyquist frequency of each data rate: −5.5 dB at 8 GHz (16 Gb/s), −2.1 dB at 12 GHz (24 Gb/s, 10 mm) and −5.5 dB at 28 GHz (56 Gb/s, emulated). The specification reference of 25 mm at 32 GT/s is more lossy (−8.77 dB at 16 GHz).
- **NVIDIA GRS channels (C11 to C13)** are not UCIe channels. They are antecedents of single-ended in-package signaling.
- **Crosstalk** is reported inconsistently (at different frequencies, as bounds or as PSFEXT relative to the IL), so it should not be compared across rows directly.
- **Limitations.** The channels are the values the papers report; they are not full S-parameter extractions of a specific package. Several loss points come from figures, and the units of "loss" differ between papers (IL, VTF or emulated channel).

---

## 5. References

Numbering follows the `R` IDs used in the tables above.

| ID | Citation | Year | DOI or source |
| --- | --- | --- | --- |
| R01 | D. Das Sharma, G. Pasdast, Z. Qian and K. Aygun, "Universal Chiplet Interconnect Express (UCIe): An Open Industry Standard for Innovations With Chiplets at Package Level", IEEE Trans. Components, Packaging and Manufacturing Technology, vol. 12, pp. 1423-1431. | 2022 | DOI not included in the PDFs read |
| R02 | M.-S. Lin et al. (TSMC and AMD), "A 32Gb/s 10.5Tb/s/mm 0.6pJ/b UCIe-Compliant Low-Latency Interface in 3nm Featuring Matched-Delay for Dynamic Clock Gating", ISSCC, pp. 586-588. | 2025 | 10.1109/ISSCC49661.2025.10904767 |
| R03 | W.-C. Chen et al. (TSMC), "A 32Gb/s 12.35Tb/s/mm2 0.36pJ/b UCIe-Like Die-to-Die Interface Featuring Edge-Triggered Transceivers in 3nm with Active LSI Packaging", ISSCC, session 8.2. | 2026 | 10.1109/ISSCC49663.2026.11409144 |
| R04 | K. Seong et al. (Samsung), "A 4nm 32Gb/s 8Tb/s/mm Die-to-Die Chiplet Using NRZ Single-Ended Transceiver With Equalization Schemes And Training Techniques", ISSCC, pp. 114-116. | 2023 | 10.1109/ISSCC42615.2023.10067477 |
| R05 | D. T. Melek et al. (Cadence), "A 0.29pJ/b 5.27Tb/s/mm UCIe Advanced Package Link in 3nm FinFET with 2.5D CoWoS Packaging". The journal version (JSSC) was read; the conference version is ISSCC, pp. 590-592. | 2026 | ISSCC: 10.1109/ISSCC49661.2025.10904754. DOI of the JSSC version TBC |
| R06 | J. Vandersand et al. (Cadence), "A 0.52pJ/bit 0.448Tbps/mm UCIe Standard Package Die-to-Die Transceiver with Low-Latency TX Clock Alignment in 3nm FinFET", Symposium on VLSI Technology and Circuits, pp. 1-3. | 2025 | 10.23919/VLSITechnologyandCir65189.2025.11075053 |
| R07 | J. Yook et al. (Samsung), "A 4-24Gb/s/wire Single-Ended NRZ Die-to-Die Transceiver with Low Latency for UCIe Standard Package in 4nm FinFET", IEEE A-SSCC, paper 1.3. | 2025 | 10.1109/A-SSCC67472.2025.11349581 |
| R08 | Z. Liu et al. (Intel), "A 32Gb/s/lane 0.83Tb/s/mm UCIe Compliant Die-to-Die Link Over 25mm Standard Package", IEEE CICC, 19-7. | 2026 | 10.1109/CICC65509.2026.11509556 |
| R09 | S. Mondal et al. (Intel), "A 48Gb/s/lane 1.24Tb/s/mm UCIe-Compliant Die-to-Die Link Over 30mm Standard Package", ISSCC, session 8.1. | 2026 | 10.1109/ISSCC49663.2026.11409120 |
| R10 | P. Kozicki, V. Szortyka and W. A. Pleskacz (Cadence), "A 320.3 fJ/Bit UCIe Advanced Package TX Driver in 28 nm FDSOI", IEEE DDECS. | 2026 | 10.1109/DDECS69233.2026.11521002 |
| R11 | J. W. Poulton et al. (NVIDIA), "A 0.54 pJ/b 20 Gb/s Ground-Referenced Single-Ended Short-Reach Serial Link in 28 nm CMOS for Advanced Packaging Applications", IEEE JSSC, vol. 48, no. 12, pp. 3206-3218. | 2013 | 10.1109/JSSC.2013.2279053 |
| R12 | J. W. Poulton et al. (NVIDIA), "A 1.17-pJ/b, 25-Gb/s/pin Ground-Referenced Single-Ended Serial Link for Off- and On-Package Communication Using a Process- and Temperature-Adaptive Voltage Regulator", IEEE JSSC, vol. 54, no. 1, pp. 43-54. | 2019 | 10.1109/JSSC.2018.2875092 |
| R13 | UCIe Consortium, "Universal Chiplet Interconnect Express (UCIe) Specification, Rev. 3.0". Cited by R08, R09 and R10; not read directly. | 2025 | https://www.uciexpress.org |

Other sources used in Part 2:

- UCIe specification, tables 5-2, 5-4 and 5-7 (screen captures; the revision does not appear in them).
- Z. Wu and J.-R. Guo, "Analysis of UCIe 48/64-GT/s Electrical Links", IEEE OJ-SSCS, 2025: eye mask, CTLE and clock architecture.
- H. You et al., "A Review of Bandwidth Enhancement Techniques for Die-to-Die Single-Ended Interfaces in Chiplets", IEEE Access, 2026: CTLE and termination.
- UCIe Consortium, Hot Chips 2023 tutorial (Electrical, Form Factor and Compliance): minimum swing of 0.4 V and maximum recommended swing of 0.85 V.
- Keysight, "Chiplet Link Validation: Breaking the Observability Barrier" (white paper): VTF limits and reach by package type, citing UCIe 3.0.
