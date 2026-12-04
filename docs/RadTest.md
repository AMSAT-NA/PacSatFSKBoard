# PacSat FSK Board Total Ionizing Dose (TID) Test Plan

This is a board-level TID test plan.  A complete, operating board (or a
pair of boards) is irradiated in steps in a Co-60 cell while being
monitored, so every part on the board is covered at once.  Parts that
drift badly can then be tested individually or replaced.

Test point taps are given as Ref.pad (package, side), where F is the
front (top) and B is the back (bottom) of the board.  Where a tap is on
a capacitor, the capacitor's other pad is GND and can be used for the
return.  TP1, TP2 and TP3 are 1 mm plated through holes; everything
else is an existing resistor or capacitor pad.

Tap references were checked against the PCB at commit d79630d.  Recheck
them if the layout changes.

## Soldering Wires to Taps

* Use thin wire (30 AWG wire-wrap or smaller) on resistor and capacitor
  pads, tacked onto the component end cap, with a dot of adhesive a few
  mm from the joint for strain relief.  Small pads have little peel
  strength and an 0402 can crack if the wire is pulled.
* Use 22-24 AWG wire in the plated through holes (TP1, TP2, TP3) for
  load currents, with a separate thin wire for voltage sensing so the
  drop in the load cable does not affect the reading.  Keep a GND wire
  paired with each load wire.
* A 1-3 m cable adds roughly 100 pF per meter.  Never tap the ILM pins
  of the eFuses directly (the ILM pin must see less than 50 pF); tap
  the ADC side of the 100k resistor instead, as listed below.  For
  other analog nodes, tap on a decoupling capacitor, or put 1-10k in
  series with the wire at the tap.

## Setup

* If possible, irradiate two boards at the same time:
  * Board 1 active: all rails on, PA keyed on a duty cycle into a
    dummy load outside the cell, and U24 holding board 2 powered off.
  * Board 2 in cold standby.

  This tests the worst-case biased parts (board 1's U24, U9, U11 and
  U60 held on) and the cold standby condition in the same run.
* Power the boards from bench supplies outside the cell.  Log the
  +5Vext and 3.3V\_IN input currents continuously.  A rise in supply
  current is the earliest sign of TID damage.
* Run the PA heat sink as in flight; the PA is transmitting in the
  cell.
* Firmware support needed:
  * Stream ADC readings (ILMs, temperatures, FWD/REV power) and all
    fault flags over CAN or USB.
  * Commands to toggle each enable (POWER\_ENABLE path, PA\_PWR\_EN,
    AX5043 PWR EN, LNA, antenna power), set the PA DAC, and stop
    feeding the watchdog.
* Dose steps: 0 (baseline), 2, 5, 10, 15, 20 krad(Si), or up to 2x the
  expected mission dose.  Measure promptly after each step
  (MIL-STD-883 / MIL-STD-750 Method 1019 give time limits), then do a
  24 hour room temperature anneal and a final measurement.  Power on
  board 2 after each step and measure there, too.
* Record every measurement at baseline so later steps can be compared
  against the same board, not just the datasheet.

## 1. Rail Voltages

Measure at each step, with each switched rail both enabled and
disabled.  Board 2 should have all rails except +5Vext and +5VAL
disabled when in cold standby.

| Rail        | Tap              | Nominal | Notes |
| ---         | ---              | ---     | ---   |
| +5Vext      | C122.1 (0805, F) | 5.0 V   | Input reference |
| 3.3V\_IN    | C175.1 (0805, B) | 3.3 V   | Input reference |
| REG\_3V3    | C40.1 (0805, B)  | 3.3 V   | Always on |
| +5VAL       | C121.1 (0805, F) | 5.0 V   | U35 output |
| +3.3VAL     | C111.1 (0805, B) | 3.3 V   | U34, RF switch LDO (board 1 only) |
| +3.3V       | TP1              | 3.3 V   | U9 output, should go below 0.1 V with POWER\_ENABLE low |
| +1.2V       | TP2              | 1.2 V   | U36 output |
| +5V         | C164.1 (0805, B) | 5.0 V   | U60 output, about 0 V with POWER\_ENABLE low |
| SSPA\_VCC   | TP3              | 5.0 V   | U11 output, about 0 V with PA\_PWR\_EN low |
| LNA\_VCC    | C196.1 (1206, B) | ~4.9 V  | After the R188 filter |
| AX5043\_3V3 | C34.1 (0805, B)  | 3.3 V   | U10 output, about 0 V with AX5043 PWR EN low |
| ANT\_3.3V   | C139.1 (0805, B) | 3.3 V   | Antenna control processor rail |

Pass: enabled rails within 2% of baseline.  Disabled rails below about
0.1 V, which shows the pass transistors still turn off.

## 2. Current Limit Trip Points

Load each rail with an electronic load and step the current up until
the device trips.  Record the trip current and check the flag, the
latch-off or retry behavior, and recovery.

| Device            | Load at                              | Set limit         | Flag |
| ---               | ---                                  | ---               | ---|
| U9 (+3.3V)        | TP1                                  | 654 mA            | Power\_Reset\_N |
| U11 (SSPA\_VCC)   | TP3                                  | 810 mA, latch-off | PWR\_FLAG\_SSPA |
| U26 (antenna)     | J7/J9 antenna connector              | 2.56 A            | ANT\_POW\_FLT\_N |
| U60 (+5V)         | C164.1, 24 AWG                       | ~300 mA           | PWR\_FLAG\_5V |
| U10 (AX5043\_3V3) | C34.1                                | ~200 mA           | PWR\_FLAG\_AX5043 |
| U7 (LNA)          | C196.1 (note 2.2 ohm R188 in series) | ~100 mA           | PWR\_FLAG\_LNA |
| U35 (+5VAL)       | C121.1                               | 50 mA             | PWR\_FLAG\_5VAL |

Pass: trip point within 10% of baseline.  The flag asserts.  U11
latches off and resets when PA\_PWR\_EN is cycled.  The MAX4995 parts
retry.

## 3. Current Monitors (ILM)

Tap on the ADC side of the 100k resistor, never at the eFuse pin.

| Signal                   | Tap              | Expected gain | Read by |
| ---                      | ---              | ---           | --- |
| U9 ILM (3.3V\_ILM)       | C187.1 (0402, F) | 0.93 V/A      | TMS570 pin 81 |
| U11 ILM (SSPA\_VCC\_ILM) | C189.1 (0402, B) | 0.75 V/A      | TMS570 pin 60 |
| U26 ILM (ANT\_POW\_ILM)  | C188.1 (0402, F) | 0.24 V/A      | U43 AIN2 |

At a fixed external load, compare the load current, the voltage at the
tap, and the firmware reading.  That separates eFuse drift from ADC
drift.

Pass: gain within 5% of baseline.

## 4. ADC Reference

| Signal  | Tap             | Nominal |
| ---     | ---             | --- |
| ADREFHI | C17.1 (0402, B) | 3.000 V (REF3130) |

Pass: within 0.2% (about 6 mV) of baseline.  If the TMS570 ADC
readings shift but ADREFHI does not, the drift is in the ADC.

## 5. Watchdog, Reset and Kill Path

| Signal                                     | Tap |
| ---                                        | --- |
| FEED\_WATCHDOG                             | R63.1 (0402, F) |
| WATCHDOG\_OUT\_N                           | R76.1 (0402, F) |
| POWER\_ENABLE                              | R221.1 (0402, B) |
| Power\_Reset\_N                            | R23.2 (0402, F) |
| Processor\_Reset\_N                        | C136.1 (0402, B) |
| HW\_POWER\_OFF\_N (before the filter)      | R117.2 (0402, B) |
| HW\_POWER\_OFF\_FILT\_N (after the filter) | C197.1 (0402, B) |

Tests:

* Watchdog: stop feeding the watchdog.  WATCHDOG\_OUT\_N should go low
  after 1.12-2.24 s for a 140-280 ms pulse.  POWER\_ENABLE follows and
  TP1 and C164.1 collapse.
* Kill: board 1 asserts the kill.  Measure the delay from board 2's
  C197.1 going low to its TP1 collapsing.  Release the kill and check
  that board 2 boots and Power\_Reset\_N releases.
* Takeover: power down board 1 or stop its software.  Check that
  board 1's ACTIVE1\_N output releases, RF\_IO\_CONTROL (C166.1) goes
  high, and board 2 takes over.  This verifies that board 1's U24
  outputs still release after being biased on.

## 6. RF Switches (Board 1)

| Signal          | Tap              | Check |
| ---             | ---              | --- |
| RF\_IO\_CONTROL | C166.1 (0402, B) | High with board 1 inactive, low with board 1 active, above the QPC8010 logic high threshold |
| RF\_SWITCH\_EN  | R106.1 (0402, B) | About 1.65 V, stable |
| +3.3VAL         | C111.1 (0805, B) | See section 1 |

Also check the RF path through both switch states with transmit power
measured outside the cell.

## 7. PA and Receive Chain

| Signal                 | Tap              | Check |
| ---                    | ---              | --- |
| DAC output (U37 VOUT)  | R79.1 (0402, F)  | Matches the DAC code |
| PA IREF                | C29.1 (0402, F)  | Bias reference |
| PA VBIAS               | C113.1 (0402, F) | Bias supply |
| PA quiescent current   | U11 ILM (C189.1), RF off, fixed DAC code | Within 10% of baseline |
| TX power and frequency | External power meter and counter, FWD\_PWR/REV\_PWR telemetry | Power within 1 dB; frequency drift shows Y2 (TCXO) drift |
| RX                     | Signal generator through a step attenuator; RSSI and packet decode on all four AX5043s | Sensitivity within about 1 dB |

## Covered by Telemetry

No taps are needed for these:

* All PWR\_FLAG\_\* lines and ANT\_POW\_FLT\_N go to TMS570 pins.
* FWD\_PWR and REV\_PWR go to the TMS570 ADC.
* Temperature sensors and BOARD\_NUM are read by the ADCs.
* The AX5043s, MRAMs and RTC are checked functionally over SPI and
  I2C.

## Pass/Fail Summary

| Item                              | Criterion |
| ---                               | --- |
| Supply current (+5Vext, 3.3V\_IN) | Investigate any rise of more than 10-20% from baseline |
| Enabled rails                     | Within 2% of baseline |
| Disabled rails                    | Below about 0.1 V |
| Current limit trip points         | Within 10% of baseline, flags and latch/retry work |
| ILM gain                          | Within 5% of baseline |
| ADREFHI                           | Within 0.2% of baseline |
| Watchdog                          | Timeout 1.12-2.24 s, pulse 140-280 ms |
| Kill and takeover                 | Rails collapse and recover, RF switch follows ACTIVE1\_N |
| PA                                | Quiescent current within 10%, output power within 1 dB |
| RX                                | Sensitivity within about 1 dB |
