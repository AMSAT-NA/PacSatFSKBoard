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

