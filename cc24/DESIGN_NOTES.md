# CC24 Clock Board – design notes (rev 0.1, 2026-12-13)

One board = 3 clocks (3x BKA30D-R5C dual-shaft steppers, 6 hands), 60 x 240 mm.
8 boards make the 24-clock wall. Shafts at X = 20 mm from the left edge, Y = 20 / 120 / 220 mm
(100 mm clock pitch), same geometry as the Vallasc clockclock24-replica gerbers.

## Files

| File | What |
|---|---|
| `cc24.kicad_pro/.kicad_sch` | root sheet with pin map + bus notes |
| `power_usb.kicad_sch` | USB-C, ESD, power path, 3V3 LDO |
| `mcu.kicad_sch` | ESP32-C6-MINI-1, EN/BOOT, LED |
| `bus.kicad_sch` | JST-XH IN/OUT, SYNC, I2C pull-ups (DNP), test points |
| `clock.kicad_sch` | 1 clock = 2x TMC2208 + 1x BKA30D (used 3x) |
| `cc24.kicad_sym`, `cc24.pretty/` | BKA30D-R5C symbol/footprint |
| `cc24.kicad_pcb` | chosen layout (see "Variants") |
| `cc24_varA.kicad_pcb`, `cc24_varB.kicad_pcb` | the two routed variants |
| `production/` | JLCPCB gerbers, drill, BOM, CPL |
| `docs/` | renders, schematic PDF |
| `firmware/board_pins.h` | pin map for the firmware |
| `tools/` | scripts that rebuild the board (placement, GND prep, routing, pours) |

## Board-level decisions

* **Assembly side:** every SMD part on the FRONT (F.Cu), one-sided JLCPCB assembly.
  Motors (THT) and the two JST-XH bus connectors (THT) on the BACK. This matches the Vallasc
  reference (motor behind the PCB, shafts through 6 mm holes, dial plate in front on spacers):
  the tallest front parts are the ESP32 module (2.4 mm) and the tactile switches (1.5 mm),
  so a 3 mm spacer to the dial plate is enough.
* **Motors on the back** are flipped so the body still extends to +X from the shaft
  (shaft 20 mm from the left edge, body to X ≈ 52 mm).
* **Bus connectors** on the back at the left edge: IN at the top short end, OUT at the bottom.
  The bus 5 V runs straight from IN to OUT as a 1.5 mm track on B.Cu (2 contacts per connector,
  JST-XH 3 A/contact). Only this board's tap goes through F1 + Q1.
* **ESP32-C6 antenna** at the right long edge between clock 1 and clock 2 (≥ 25 mm from each motor),
  antenna flush with the board edge, Espressif keep-out (footprint rule area) left copper-free on all layers.
  The board *ends* are occupied by the motors, so "antenna at a short end" was not possible.
* **USB-C** at the right edge (reachable from the side when mounted), BOOT/RST buttons next to the module.
* **Mounting holes:** 6x M3 (3.2 mm), copper keep-out Ø6 mm on all layers. Positions (X/Y mm):
  (9.5/70), (50/70), (9.5/170), (50/170), (3.6/236.4), (56.4/3.6) – all outside the motor bodies
  so stand-offs on the back clear the motors.
* **Test points** TP1–TP7 (Ø1.5 mm pads) on the front: 5V_BUS, 3V3, GND, SDA, SCL, SYNC_IN, SYNC_OUT.
* **Clock blocks:** the three clocks use the identical driver/passive placement (same offsets
  relative to each shaft), so the layout reads as one repeated block.

## HW/SW sanity check

### Strapping pins (ESP32-C6)
| Pin | Use | Level at reset | OK? |
|---|---|---|---|
| GPIO8 | – | 10k pull-up (HIGH) | ✓ required HIGH for download mode, don't care for SPI boot |
| GPIO9 | BOOT button | 10k pull-up (HIGH = SPI boot, button LOW = download) | ✓ |
| GPIO15 | status LED + 10k pull-down | LOW | ✓ GPIO15 only selects the JTAG source when `EFUSE_JTAG_SEL_ENABLE` is burnt (not by default), so USB-Serial-JTAG works. Don't burn that eFuse. |
| GPIO4/5 (MTMS/MTDI) | C2 STEP_A / DIR_A | floating into TMC inputs | ✓ only used as SDIO-slave timing straps; nothing drives them at reset |
| U0TXD/U0RXD (16/17) | C3 STEP_B / DIR_B | ROM log toggles TXD | ✓ harmless: EN_N is pulled high, power stage off. The driver's internal step counter may advance by a few 1/8 steps (≤ 0.2°); the firmware re-references anyway. Optional: burn `EFUSE_UART_PRINT_CONTROL` to silence the ROM log. |

* **EN_N** (GPIO14) has a 10k pull-up → all six drivers are disabled from power-up until the
  firmware drives GPIO14 low. ✓

### Microstepping / step-rate budget
* BKA30D/VID28 class motors: 1/3° per full step → **1080 full steps / rev** (verify on the real motor).
* TMC2208 interpolates every microstep setting to 1/256 internally (StealthChop) → silence does not need 1/16.
* Worst case "fast spin" 1 rev in 2 s, all 6 hands moving:
  * 1/16: 17 280 steps/rev → 8.6 kHz per motor → **51.8 k steps/s** total
  * 1/8: 8 640 steps/rev → 4.3 kHz per motor → **25.9 k steps/s** total
* One GPTimer ISR (IRAM) on the 160 MHz C6 core costs roughly 1.5–3 µs per tick
  → ~4–8 % CPU at 26 kHz, ~8–15 % at 52 kHz on top of Wi-Fi and I2C.
* **Decision: 1/8 microstep (MS1 = MS2 = GND)** – halves the interrupt load, no audible difference
  thanks to the 256x interpolation. Changed in the schematic (was 1/16).
* Recommended firmware approach: a fixed 32–40 kHz GPTimer tick, per-motor DDA/Bresenham step generation,
  STEP pins written in one go via `dedic_gpio` (CPU-dedicated GPIO bundle), speed profiles computed in a task.
  RMT on the C6 has only 2 TX channels, MCPWM only one unit – not enough for 6 independent motors.

### Driver current, 5V, standstill
* R_SENSE = 1 Ω, VREF = 1.65 V → I_RMS ≈ 150 mA, about 8x the coil current (~19 mA at 5 V / 260 Ω).
  The driver never limits the current: it acts as a voltage-mode H-bridge with sine microstepping. ✓
* PDN_UART pulled low (10k) → automatic standstill current reduction enabled. With voltage-limited
  gauge motors this mainly reduces heat; the hands are held by the motor's gearbox/detent. ✓
* 5VOUT bridged to VS through **10R** (R18/R22/R28/R32/R38/R42, 0402, LCSC C25077, Basic, fitted).
  Source: Trinamic TMC220x family datasheet (TMC2209 rev1.08, section 3.3 "5V only supply", Fig. 3.3):
  for VS = 4.7–5.4 V an optional resistor from VS to 5VOUT bypasses the internal regulator; the figure uses 10R,
  the 2.2–4.7 µF cap on 5VOUT stays. Note from the same section: the standby function does not work when bridged.
* VS minimum 4.75 V: PSU set to ~5.2 V, fed into the middle of the 8-board chain;
  drop on one board ≈ 0.06 V (PPTC 0.21 Ω) + 0.02 V (P-FET) → ≥ 5.0 V at the drivers. ✓

### Bus / addressing
* SYNC_IN: 1k series + 10k pull-down → an unpowered or not-yet-released previous board reads LOW. ✓
  HIGH level from a 3.3 V output: 3.3 · 10k/11k = 3.0 V. ✓
* SYNC_OUT: Hi-Z after reset; the next board's pull-down keeps it LOW until the firmware drives it HIGH. ✓
* I2C pull-ups (4.7k, DNP on every clock board) belong on exactly one place: the master.
  With 8 boards and ~2 m of cable at 100 kHz, 4.7k gives ~1 µs rise time; use 2.2k at the master if needed.
* All slaves start at address 0x08 and only ACK while their SYNC_IN is HIGH; after getting their address
  they raise SYNC_OUT. ✓ (firmware)

### USB
* D+ → GPIO13, D− → GPIO12 directly (USBLC6-2SC6 ESD in between). CC1/CC2 5.1k pull-downs. ✓
* VBUS → B5819W → +5V; the bus path has an AO3401A switched off by VBUS, so USB never back-feeds the chain. ✓
* Full-speed USB (12 Mbit/s) is tolerant: the pair is routed short and parallel; exact 90 Ω is not critical.

### Open points / risks
1. **ESP32-C6-MINI-1-N4 (C5736265) is out of stock** at JLCPCB; Alt_LCSC C6553337 (-H4, same footprint) noted on U3.
2. **Motor coil pairing** (A1–A2 / A3–A4) is assumed – check with an ohmmeter (~260 Ω per coil) before ordering.
3. **No homing sensors**: VID28-type motors have no end stop. The Vallasc design used hall sensors (6x HAL3144).
   This board has no free GPIO for that (all 22 are used). Calibration must be done in software
   (store positions in NVS, manual calibration via the web UI), or add an I2C GPIO expander + hall sensors in rev 0.2.
4. 5VOUT↔VS bridge: resolved, 10R per the TMC220x datasheet (see above). Cross-check against the TMC2208-specific datasheet when you have it.
5. The schematic files were edited partly by script (labels, test points); ERC is 0 errors / 0 warnings.
6. Not committed to git yet: the local commit was blocked by the permission check in this session.

## Routing

### Variants
| | A: 2 layers | B: 4 layers, all autorouted | **C: 4 layers + hand-drawn bus (chosen)** |
|---|---|---|---|
| Stack-up | sig+GND / sig+GND | sig / GND / +5V / sig | sig / GND / +5V / sig |
| STEP/DIR | autorouted | autorouted | **hand-drawn bundle**: 12 lanes, 0.6 mm pitch, 45° chamfers, identical per clock |
| GND reference | pours broken up by tracks | continuous In1 plane | continuous In1 plane |
| DRC / unconnected | 0 / 0 | 0 / 0 | 0 / 0 |
| Cost (JLCPCB) | lowest | 4-layer | 4-layer |

`cc24.kicad_pcb` = variant C. A and C are also kept as `cc24_varA.kicad_pcb` / `cc24_varC.kicad_pcb`
(B is reproducible with `tools/route_variant.sh varB 4`).

### How the board is routed (variant C)
* Each clock block: driver A at 0°, driver B rotated 180° (same block, mirrored), so both drivers' STEP/DIR pins
  face the central bus corridor. All three clock blocks are identical.
* **STEP/DIR bus (scripted, locked):** F.Cu escape from the pin → via → B.Cu nested L-turn 4–5 mm from the
  driver (clear of the shaft hole) → vertical lane in the corridor X = 32.0…36.2 mm, 0.6 mm pitch (0.2 mm track,
  0.4 mm gap), 45° chamfers. Lane order per clock: STEP_A, DIR_A, DIR_B, STEP_B; clock 3's lanes run through the
  middle of clock 2's group. Clock 1's group runs down to the MCU, clocks 2/3 run up to it.
* Freerouting 2.6 (headless, Java 25) only routes the rest around the fixed bus: the MCU fan-out from the
  bus ends to the ESP32 pins, EN_N, power, USB, motor outputs, bus/SYNC/I2C.
* Net classes: Default 0.2 mm / 0.15 mm clearance, Power (+5V, +3V3, GND, VBUS) 0.3 mm, Bus5V tap 0.8 mm,
  USB 0.25 mm. 5 V pass-through IN→OUT: hand-placed 1.5 mm track on B.Cu.
* GND: In1 plane, pours on F.Cu/B.Cu, 4-via arrays in every TMC2208 exposed pad, pin 3/13/18 stubs into the pad,
  vias in the ESP32 centre pads, stitching vias on a 6 mm grid + one per small pour island.
* Antenna keep-out (module rule area) is copper-free on all four layers.
* Still autorouted and less regular: the short ESP32 fan-out next to the module and the motor-output
  stubs inside each clock block. Functionally fine (DRC clean), but not hand-polished.

### Production (`production/`)
* `gerber/`: 4 copper layers, masks, paste, silkscreen, outline, PTH/NPTH drill + maps (KiCad job file included).
* `cc24_BOM_JLCPCB.csv` / `cc24_CPL_JLCPCB.csv`: front-side SMD assembly, 24 BOM lines, 105 placements.
  Check the rotations in the JLCPCB preview (QFN, SOT-23 and the USB-C usually need a correction).
* `cc24_manual_parts.csv`: hand-soldered parts (3 motors, 2 JST-XH on the back) and DNP (R13/R14 I2C pull-ups).

