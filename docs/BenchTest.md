# Initial Board Bring-up

Do this on every new board before the bench tests below.  Record the
board serial number, the configuration options, and every measurement.
They are the baseline for later testing, including the TID test in
RadTest.md.  The rail taps are the same as in RadTest.md.

## 1. Check the Assembly

* Run `./BoardConfig.py $OPTS -list` with the options the board was
  built with and check the configuration parts against the board,
  especially the board number resistors (R91/R93), the dual-board and
  power-off parts, the antenna/diplexer/coupler parts, and U34 on
  board 1.
* Record whether U3 is the LMK1C1106-Q1 or the commercial
  LMK1C1106PWR.
* Check orientation of all ICs, Y2, and the LEDs.  Look for bridges on
  U2 and the QFNs.  X-ray the bottom pads (U27, U2, U3 and the QFNs)
  if possible.
* The PA heat sink must be on before the PA is keyed.

## 2. Unpowered Resistance Checks

Measure each rail to GND, and +5Vext to 3.3V\_IN.  None should be a
short.  Readings will drift as the capacitors charge, so record the
settled value and compare against other boards.

| Rail        | Tap |
| ----------- | --- |
| +5Vext      | C122.1 (0805, F) |
| 3.3V\_IN    | C175.1 (0805, B) |
| REG\_3V3    | C40.1 (0805, B) |
| +3.3V       | TP1 |
| +1.2V       | TP2 |
| +5V         | C164.1 (0805, B) |
| SSPA\_VCC   | TP3 |
| LNA\_VCC    | C196.1 (1206, B) |
| AX5043\_3V3 | C34.1 (0805, B) |
| ANT\_3.3V   | C139.1 (0805, B) |
| +3.3VAL     | C111.1 (1206, B) |

## 3. Configure the USB Chip

* Plug in USB with no other power.  Only the USB section is powered,
  and USB power to the main board is off by default, so D2 (blue,
  +5Vext) should stay off.
* Check that the device enumerates, then configure it as described in
  "Setting up the USB chip" in Design.md.
* Unplug and replug, and check that both serial ports appear and that
  `cygpio` works.

## 4. First Power Up

* With no firmware, the watchdog (U6) will drop POWER\_ENABLE every
  1.12-2.24 s, cycling +3.3V, +5V and +1.2V.  Disable it for the rail
  checks with `sudo cygpio 1 nowdog 1`, or temporarily fit R161 (remove
  it afterwards).
* Power from current-limited bench supplies through the PC104: 5V on
  J2 pin 25 or 26, 3.3V on J2 pin 27 or 28, GND on J2 pins 29, 30 and
  32.  Start with low current limits.  Do not also enable USB power
  with `cygpio 1 power 1`.
* Nothing should be on the external power-off input; open is "on".
* Check the input currents and that nothing is getting hot.  Record
  the input currents.
* Check the rails:

| Rail        | Tap              | Before firmware | Source |
| ----------- | ---------------- | --------------- | ------ |
| REG\_3V3    | C40.1 (0805, B)  | 3.3 V           | 3.3V\_IN through L29 |
| +3.3V       | TP1              | 3.3 V           | U9, POWER\_ENABLE |
| +1.2V       | TP2              | 1.2 V           | U36, after U9 PG |
| +5V         | C164.1 (0805, B) | 5.0 V           | U60, POWER\_ENABLE |
| +3.3VAL     | C111.1 (1206, B) | 3.3 V           | U34, board 1 only |
| AX5043\_3V3 | C34.1 (0805, B)  | off             | U10, firmware enable |
| LNA\_VCC    | C196.1 (1206, B) | off             | U7, firmware enable |
| SSPA\_VCC   | TP3              | off             | U11, PA\_PWR\_EN |
| ANT\_3.3V   | C139.1 (0805, B) | off             | U59, ANT\_EN from TMS570 |

* POWER\_ENABLE (R221.1) and Power\_Reset\_N (R23.2) should be high.

## 5. Watchdog

* With the CPU still blank, re-enable the watchdog
  (`sudo cygpio 1 nowdog 0`, or remove R161).  WATCHDOG\_OUT\_N
  (R76.1) should pulse low for 140-280 ms every 1.12-2.24 s, and TP1
  and C164.1 should collapse with each pulse.
* Disable it again before programming.

## 6. Clocks

* Y2 output: 16 MHz clipped sine, at least 0.8 Vpp.
* U3 CLKIN (pin 1): clean CMOS from U4.
* U3 outputs: Clock\_TX (pin 6), Clock\_RX1 (11), Clock\_RX2 (13),
  Clock\_RX3 (14), Clock\_RX4 (3).
* Record the frequency offset.  It is the baseline for TCXO drift.
* Use a low capacitance probe.  Don't probe the 32.768 kHz crystal
  directly, check the RTC from firmware instead.

## 7. Program the Processors

Follow "Initial Board Programming" in Design.md: the TMS570 through
JTAG with the watchdog disabled, then the ACP sysconfig and the ACP
application.  Check the boot messages on both serial ports.

## 8. Functional Checks

* All four MRAMs: write, read back and verify.
* RTC: set the time and check that it keeps time.
* BOARD\_NUM (TMS570 pin 59) reads the right board number for the
  configuration.
* I2C: both ADS1015s and the temperature sensors respond.
* CAN: both buses talk to another node.  Terminators should only be
  fitted at the bus ends.
* Enable each switched rail from firmware and check its voltage and
  that its fault flag stays inactive: AX5043\_3V3, LNA\_VCC (about
  4.9 V), SSPA\_VCC, ANT\_3.3V, and antenna power on J7.
* ADREFHI (C17.1) is 3.000 V.
* ILM readings are about zero with no load and track a known load.
* PA, with the heat sink on and a dummy load on the output: start
  with a low DAC setting and check the quiescent current on the
  SSPA\_VCC ILM, then step up.  Compare FWD\_PWR/REV\_PWR telemetry
  with an external power meter.
* Receive: signal generator through a step attenuator into each RX
  path, and check RSSI and packet decode on all four AX5043s.
* Do the RF loopback test in Design.md to check the whole RF chain.
* For a board pair, check the kill line and takeover (see the kill
  line glitch test below and RadTest.md section 5).

For flight boards, after the final programming, do the steps in
"Things to do after final programming" in Design.md, and make sure
R161 is not fitted.

# Bench Tests

Bench tests to perform:

* EPS minimum supply: run at the EPS minimum supply voltage while
  keying the PA, and watch for resets.

* PA peak current: measure peak SSPA\_VCC current at full transmit
  against U11's 810mA limit.  The limit accuracy isn't guaranteed
  below 1A, so if the peak is within about 100mA of the limit, change
  R39 to about 3.65k (910mA).

* Antenna deploy current: draw 2.6A from the antenna power output on
  J7 (from 3.3V\_IN, shared with REG\_3V3 and +3.3V) and watch
  for resets.

* I2C rise time: with only the TMS570 internal pull-ups (R154/R155
  DNP) and the PC104 bus connected, measure SCL/SDA rise time and
  compare to the I2C spec for the clock rate used.  Repeat at
  temperature extremes if possible.  Install R154/R155 if marginal.
  Do this with all I2C devices in place, including the external PC104
  connection.

* TH4 offset: measure the difference between the TH4 reading and the
  PA case temperature.

* J11 cable fit: measure USB-C plugs and strain reliefs against the
  17mm/16mm limits in the ICD.

* Thermal vacuum: confirm PA junction temperature with the heat sink,
  and check the board temperature near R78 stays below about 115C.

* PA output power: on the first new board, measure PA output power
  and compare against the 32dBm (32.5dBm with FSK) measured before the
  PA output rework (R197 removed, C117 changed to 16pF).

* Input overshoot: hot-plug the supply and scope REG\_3V3 and +5Vext
  with the new 1uH/22uF input filters.  Use short, heavy leads to a
  low output impedance supply as the worst case.  The old board
  (3.3uH/10uF) had about 200mV of overshoot on 5V and none on 3.3V.
  Fit the optional damping (C194/R137, C195/R142, about 0.22 ohm) if
  needed.

* Cold PA output: the cold test showed about 2dB less PA output and
  about 1dB less receive sensitivity at 0C, but it was done with gel
  ice packs on the board and the shields off.  First repeat with a
  room temperature gel pack on the board and no cooling to see if the
  packs' dielectric loading explains it.  If not, check PA bias
  against temperature (DAC setting and PA quiescent current), cooling
  with freezer spray or a cold chamber so nothing touches the RF
  section.

* Desense: transmit at full power into (a) an antenna a few cm from
  the receive antenna and (b) a dummy load, and read RSSI and
  AGCCOUNTER (0.75dB/step) on all four AX5043s with TX off and on.  Do
  this with FSK, and BPSK if used.  The old board showed no RSSI change
  on any receiver, and AGC +3 steps with the nearby antenna and +1
  step into a dummy load.  For a dB figure, do a conducted test: signal
  generator into the RX port through a step attenuator, set to about
  10-50% packet loss with TX off, then key TX and see how much
  attenuation must be removed to get back to the same packet loss.

* 1.5GHz-2.5GHz noise: the old board had a weak (about -80dBm,
  near-field) hump between 1.5GHz and 2.5GHz whenever 5V was applied,
  even with USB unplugged and the LNA, AX5043s, and CAN off.  It
  peaked on the bottom of the board near the PC104 connector, not on
  the power leads.  Possibly back-feeding into the old USB section.
  Re-check on the new board under the same conditions (5V only, USB
  unplugged, near-field probe).  If still there, check the RTC (lift
  R48 and D6).

* Clock: check the clipped sine to CMOS converter (U4) at the TCXO
  minimum output level (0.8Vpp) and at temperature extremes for duty
  cycle and missing or double edges.  Also check the clock is clean
  before Power\_Reset\_N releases at power up, as the U4 bias network
  (R146/R156/C190) takes a few ms to settle.

* Kill line glitches: with two boards connected, scope board 2's
  HW\_POWER\_OFF\_N (R117.2) and filtered HW\_POWER\_OFF\_FILT\_N
  (C197.1), triggering on any low-going edge.  Repeatedly cycle
  board 1 through power on and off (both slow and fast supply ramps),
  TMS570 resets, and watchdog resets, with the TMS570 pins both
  driven and tri-stated.  Pass if no low pulse lasts long enough to
  pull C197.1 below U5's VIL (0.8V), which takes about 65us of
  continuous low through R232/C197.  Also probe node N (U24
  2Y/6Y/5A) directly to see how big any glitches are, to judge the
  margin.  If glitches come close, increase C197.

* Check the POWER\_ENABLE output line for oscillation when turning the
  power on and off from the other board.  The glitch filter gives a
  slow rise, which can cause oscillation on the output.  No reasonable
  Schmitt trigger parts could be found that were space rated.
  
  If oscillation happens, the amount of hysteresis is set by R232 and
  the feedback resistor R236.  You can raise it a lot without a board
  change, as long as you stay inside two limits:

  Line pulled low, U5 pin 4 high: U5 pin 1 = 3.3 × R232 / (R232 +
  R236).  This must stay under VIL, 0.8V, so R232/R236 must be below
  about 0.32.

  Line released, U5 pin 4 low: U5 pin 1 = 3.21 × R236 / (R236 + R232
  + 6.43k).  This must stay above VIH, 2.0V, so R236 must be more than
  about 1.65 × (R232 + 6.43k).

