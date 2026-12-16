PacSat AFSK Board Interface Control Document
============================================

Copyright Corey Minyard, 2026
Licensed under CC BY-SA 4.0

March 10, 2026
Revision: 0.2

## Version History

| Revision | Date         | Author(s)         | Change Log |
|--------- |------------- |--------------     |----------- |
| 0.1      | 2024-10-10   | C Minyard (AE5KM) | Initial Revision|
| 0.2      | 2026-03-13   | C Minyard (AE5KM) | Rework for Version 3|

# Introduction

This document describes how the PacSat AFSK board interfaces with
other boards and system components of a satellite.  It describes both
hardware and software interfaces.

Note that this document mentions "latch up".  This generally means
latch up and/or back power (signal latch up).

# System Description

The figure below show the block diagram of the PacSatAFSK board:

![Alt text](PacSatAFSK-BlockDiagram.svg "PacSat AFSK Board Block Diagram")

Not show are control and telemetry lines from the CPU to various parts
of the system and clock distribution, as that would clutter the
diagram unnecessarily.  It does not show temperature measuring
devices, for example.

The top of the diagram shows connections to the PC104 connector, the
bottom shows RF connections to antennas and to the redundant board.

See the Design document for details on the board internals.  This
section just provides an overview.

## Physical Board Layout

The board uses the physical layout described by the Pumpkin Space
CubSatKit(TM) PCB specification at
https://www.pumpkinspace.com/supporting-documents.html

### Mechanical Considerations

The board violates top and bottom spacing in some places, primarily
because of the requirements for heat sink on the PA, but also on some
connectors.

#### PA Heat Sink
The heat sink for the PA extends well below the bottom of the board,
which affects the board below this one in a stack.  The bottom of the
plate is about 6.5mm below the board (3.3mm standoffs plus the 3.175mm
plate), the washers and nuts reach about 8.1mm, and with the M1.6 x
12mm screws given above the screw tips reach about 10mm.  In a 15mm
stack there is about 13.4mm between the bottom of this board and the
top of the board below, so the board below must keep anything taller
than about 3mm out of the area under the heat sink.  That area is at
least 25.8mm x 11.6mm (larger if a larger heat sink is used), centered
on the four mounting holes H6-H9, about 75.1mm from the left edge and
28.8mm from the bottom edge of the board as viewed from the top with
the PC104 connector facing up.  Cutting the screws to length after the
nuts are torqued raises that to about 5mm.  Allow extra room for the
copper braid or foil to the spacecraft structure.  If the board below
can't meet this, put this board at the end of the stack, or with the
heat sink facing a structure panel.

You could machine a heat sink out of copper or tellurium copper to
meet the requirements specified in the "Heat Sink for the Power
Amplifier" section.  You need to worry about TH4, as discussed in that
section, but if you machine the heat sink, building standoffs in the
copper and thread the copper, you get rid of the protrusions from the
nuts on the bottom of the heat sink, you can use thinner copper, and
you can bring it closer to the board.  With TH4 there you would need
1mm of clearance, but you can machine a pocket for TH4 if necessary.
You could probably get the whole thing down to just over 4mm, much
better than the 10mm with copper bar and nuts.

#### Board1 shared antenna connectors

On a board1 with shared antennas, P24 and P26 are right-angle MMCX
connectors on the bottom of the board, roughly 4mm tall, with cables
exiting toward the nearest board edge.  The board below must keep
that area clear.

## Power Supply

The power supply takes 5V and 3.3V and uses that to supply the rest of
the board.  Power inputs have inductors and capacitors to control
surge current on power up.

An external power disable line, HW\_POWER\_OFF[12]\_N, allows an
external device to power down all parts of the board except for +5Vext
and +3.3VAL, as described below.

The power supply has separate power zones for different parts of the
board.  These are:

* 5V\_IN - Power directly from the PC104 or the USB power supply.

* 3.3V\_IN - Power directly from the PC104 or the USB power supply.

* +5Vext - The main power input for 5V, filtered from 5V\_IN.  This is
  used as inputs to the power converters and limiters, to power the
  RTC and for biasing the ACTIVE\_N line.  It is not current limited.
  
* REG\_3.3V - The 3.3V externally supplied power.  This is used for
  some control and the watchdog timer so they are available even when
  the board is powered off by the WDT.  This is not current limited;
  anything on this bus must be unable to latch up.
  
* +5V - This is a switched line that powers the CAN bus transceivers
  and a few other things.  It is current limited to 300ma.

* +3.3VAL - Supplies power to the RF switches, which run on 3.3V and
  must be powered when the board is disabled.  There is no latch up
  protection for this bus, just current limiting, as the RF switches
  are not subject to latch up.
  
* +1.2V - Main power for the CPU.  HW\_POWER\_OFF[1-2]\_N will disable
  this.  This is current limited by the +3.3V limiter.

* +3.3V - This is the main I/O supply for the CPU and power for the
  MRAMs and the RTC.  It is current limited to 654ma and derived from
  REG\_3.3V.
  
* AX5043\_3.3V - This is a separately switched power, off by default,
  that powers all the AX5043 chips.  The CPU must enable power to
  these through a GPIO.  This is current limited to 200ma and derived
  from REG\_3.3V.
  
* SSPA\_VCC - This is +5V to the PA.  This is off by default and the
  CPU must enable it with a GPIO before it can transmit.  This is
  current limited to 810ma and derived from +5Vext.  This is a
  latch-off circuit breaker, so if the limit is exceeded past the
  blanking time the limiter turns off and software must cycle the
  enable to reset it.  Software should monitor the SSPA\_POWER\_GOOD
  line.  This is a power good signal, high when SSPA\_VCC is on and
  above about 3V.  It is also low whenever the limiter is disabled,
  so it only indicates a fault while PA\_PWR\_EN is asserted.
  Normally software will only power this when transmitting, anyway.
  
* LNA\_VCC - This is +5V to the LNA.  This is off by default and the
  CPU must enable it with a GPIO before it can receive.  This is
  supplied from +5Vext and current limited to 100ma.  There is a
  resistor option to always have this enabled.
  
* ANT\_3.3V - This powers the antenna control processor and the ADC
  devices it controls.  It is on a power switch hooked to +3.3V and
  thus is current limited by that supply.
  
* There is a 2A capable 3.3V power supply over the antenna control
  connector switched by a power limiter.  This is derived directly
  from 3.3V\_IN.  This is for powering the antenna device and for the
  burn wire.  The limiter is a latch-off circuit breaker set to about
  3A; if the limit is exceeded the limiter turns off and
  ANT\_POWER\_EN (driven by the antenna control processor) must be
  cycled to reset it.  ANT\_POW\_GOOD goes to the TMS570.  This is a
  power good signal, high when the output is on and above about 2.4V,
  and low whenever the limiter is disabled, so it only indicates a
  fault while ANT\_POWER\_EN is asserted.

In addition, each AX5043 has a separate power control line from the
CPU.

## Temperature Measurement

Four temperature sensors are on the board, one by the CPU, one in the
power supply, one by the clock circuitry, and one near the PA.  These
are thermistors that feed into A/D converters on the CPU.

## CPU

The TI Hercules CPU, a TMS5700914APGEQQ1 specifically, is a CPU
designed for automotive use.  It has two ARM Cortex-R4F processors
running in lockstep for detection of errors.  It does not have the
ability to split the CPUs for independent execution, the dual CPUs are
only used for lockstep processing.  It provides the I2C, SPI, and
GPIOs for controlling the rest of the board, and the CAN bus and GPIOs
for communicating off the board.

If memory is an issue, as an option, the TMS5702134DPGEQQ1 appears to
be drop-in compatible with the above CPU but with twice the FLASH and
RAM.  It will require some programming changes.

### CAN

The CAN bus is an automotive communication bus designed for harsh
environments.  It is used to communicate off the board.  Two CAN
busses are available.

The CAN bus devices are only capable of CAN 2.0A and CAN 2.0B,
generally they are used with CAN2.0B for the 29-bit address.  They
cannot do CAN-FD, and are thus limited to 8-byte data messages.

The CAN bus terminations are on the board by default; see the CAN bus
section under Board Configurations for details.

### MRAM

8MB of MRAM is available on one of the SPI busses for storage of state
information.

### RTC

A real-time clock is available so the board has accurate time even
when off.  The battery input comes from +5Vext, and this has a large
diode-protected capacitor array so that even if external power is not
available time can be kept over an hour. This will always be powered
when power is available.

### Watchdog Timer

A watchdog timer on the board will power-cycle the CPU by disabling
+1.2V, +3.3V, and +5V if the CPU does not toggle its FEED line once a
second.  Generally software should toggle it much more often, right at
startup and at least every 500ms.  Powering off the CPU will cause all
other power except REG_3.3V, +5Vext, and +3.3VAL to be returned to
their default, disabled, so it effectively powers off the whole board.

The USB interface GPIO\_3 can be set to 1 to disable the watchdog
timer. R161 can also be installed to disable the watchdog timer.

## RX

The RF subsection consists of the section used for receiving signals.
It can receive on 4 different frequencies simultaneously.

### Frequency Spacing

You must be careful to keep the receive frequencies sufficiently far
apart.  How far apart the frequencies need to be depends on the
modulation type and modulation factor (MF).  The minimums are:

| Modulation  | Spacing       |
|------------ |-------------- |
| FSK MF=2    | 10x data rate |
| FSK MF=.5   | 5x data rate  |
| AFSK (1200) | 100kHz        |

More is better.

Theoretically, some LO power will leak out of the AX5043s receive port
and into the splitter, which will leak that into the other AX5043
inputs.  The leakage is small, but the receivers are very sensitive.
If this is in the passband of another receiver, it can negatively
affect it.  However, measurement has not found any LO leakage down to
-120dBm on the RX lines.  The LNA in the AX5043 is probably blocking
this.

### LPF (RX)

The Low Pass Filter on the antenna input keeps 440MHz from the
transmitter out of the receiver to avoid desensing during transmit so
you can transmit and receive at the same time.  It has a relatively
low loss (<1dB) to keep the sensitivity of the receiver high.  Its
cutoff is 176MHz.

### LNA

The Low Noise Amplifier provides ~20dB of gain to the input signal
from the LPF.

### BPF (RX)

The Band Pass Filter filters the output of the LNA to the 144-148MHz
band to avoid aliasing in the AX5043 chips and to remove strong
signals that might affect RX.

### RF Splitter

The RF splitter takes the output of the BPF (at 50 ohms) and splits it
into four separate signals (at 50 ohms).  Each signal is about 6.5dB
lower than the input signal.  The LNA increases power to account for
this loss.

### AX5043 (RX)

The AX5043 receivers take the RF from the splitter and receive AFSK
signals.  They may be configured to receive other FSK-type signals,
too.  The processor communicates with these over a SPI bus.

## TX

The board has one transmitter for sending FSK-type signals.  The main
transmission format is G3RUH, though it can dynamically switch to
other FSK modulation formats under software control.  It can do over
100kb/s with proper configuration. It can transmit at approximately
32dBm, though this can be reduced in the AX5043 and by bias control
into the PA.  It is designed for the 430-440MHz range.

### AX5043 (TX)

The AX5043 receives data over SPI from the CPU for transmission.
There is some filtering done on the output of this.  The output here
can be up to +16dBm.

### PA

The PA takes the signal from the AX5043 and amplifies it to up to
33dBm.

### DAC for Bias

The bias for the PA comes from a DAC on the SPI bus.  This allows the
bias to be controlled to change the efficiency and amplification of
the PA.  For fixed bias, the DAC can be removed and a resistor
installed.

### LPF (TX)

The matching circuit and LPF on the output of the PA reduces output
noise.  Its 3dB cutoff is 460MHz.  It introduces ~1dB of loss, giving
the maximum 32dBm power output.

### Power Measurement

An optional power measurement circuit provide transmit and reflected
power measurements with a directional coupler on the board.  It can be
depopulated if not required.  The measurement of output power is
fairly accurate, but the measurement of reflected power is not
terribly accurate.  Good enough to know if the antenna is working ok.
See the directional\_coupler document in the sim directory for
details.

This can be removed if not required.

## Dual Board Fault Tolerance

The board, as described in the design document, can operate in a
dual-board fault tolerant configuration.  Signals run over the PC104
to allow two boards to control each other and communicate so they can
decide that one board is active and the other is standby.  If a board
fails, the other board can detect this, take over operation, and power
cycle the failed board to hopefully bring it back up.  If a board has
a hard failure, the other board can disable it.

The boards are called "board1" and "board2".  Resistors on the board,
R91 and R93, tell the CPU which board it is.  Presence of R93 makes it
board 1, presence of R91 makes it board 2. A board configured for
stand-alone is called "board0" and should have R93 populated.

This entire section is optional and may be removed; all the resistors
for choosing the boards may be unpopulated or you can use specific
ones as latch-up protected I/O on the PC104.

In addition, board1 and board2 may share antennas through switches on
board1.  In this configuration board2 does not have the RF portion
(TX/RX Switch) of the active/standby circuitry (or has it disabled and
bypassed).  Board 1 does All TX/RX switching.

Or board1 and board2 may have their own independent antennas.  In this
case the active/standby RF switching is not populated on both boards.
A splitter/combiner may also be used to share antennas, but incurs
3.25dB of loss for transmit and receive.

Software may be configured to auto-detect configuration:

Board 0 - A board goes into this configuration if another board is not
present (OTHER\_PRESENCE\_N is not asserted), whether it is configured
as board 1 or board 2.

Board 1 - If another board is present and R91/R93 configured for board 1.

Board 2 - If another board is present and R91/R93 configured for board 2.

Note that the Active/Standby section in the Design document discusses
software configurations for active/standby handling.

### Fault Tolerance Improvement of MTTF

The main point of the fault tolerance is to increase the time before
both boards fail.  I'm using MTTF (Mean Time To Failure) as opposed to
MTBF (Mean Time Between Failure) because you can't replace the boards
so MTTR (Mean Time To Repair) is infinite, and MTBF doesn't really
apply.

Unfortunately, the improvement is not as great as you might imagine.
In the best case (no radiation aging, random failures) with two boards
running at the same time you would get an MTTF improvement of 1.5.
However, there are some caveats here:

* The dual board configuration still has a few non-passive single
  points of failure: The TX and RX switches (in that configuration)
  and certain failures of the dual-board lines.  These should be
  higher reliability than other parts, but they still hurt the MTTF.
  Of course, the satellite may have other single points of failure in
  the power supply and such.
  
* If both boards are running, both boards are getting the same
  radiation aging, at least on the processor, MRAMs, and power system,
  and a few other components that are always running.
  
* Some single events can take out both boards.  This can be radiation
  events, but also fault propagation through shared lines like I2C or
  CAN.
  
So with the configuration where both boards are powered, you probably
aren't doing much better than an MTTF improvement of 1.2 or 1.3.  Both
boards are getting radiation aging at the same time, so the MTTF is
reduced from the random only case.  The main aging component is
probably the PA.  It has the most power usage and the most thermal
cycling.  In this configuration the PA is not used on both boards at
the same time, so it benefits from being a cold standby and radiation
aging doesn't add as much there.  Without that the MTTF improvement
would be even smaller.

You could solve the most critical non-passive single points of
failure:

* You could replace the RF switches with a splitter/combiner.  On
  transmit and receive the splitter/combiner loses 3dB plus insertion
  loss (0.25dB usually) or so.  So it's pretty bad.  But both boards
  could then transmit and receive at the same time.

* You could have separate antennas for both boards.  This would really
  be best; you could eliminate the switches and the small loss from
  those and both boards could transmit and receive at the same time.
  Plus a single failed antenna deployment would not fail the mission.
  If you can get a dual band antenna, you could use the diplexer on
  the board to cut the number of antennas.

That leaves U24 (the buffer driving the OTHER\_HW\_POWER\_OFF_N line
to the other board). If its output fails stuck low (for instance from
radiation aging) it holds the other board powered off. In hot standby
that is a double fault: U24 would have to fail on a board that was
already not working. In cold standby it is effectively a single point
of failure, because the active board's U24 drives the power-off line
continuously for the whole mission and must release when that board
fails. The same applies to the U24 output driving ACTIVE1\_N on board
1, which must release so the RF switches move to board 2. Use the
SN54SC6T06-SEP (radiation lot tested) for a cold-standby flight build.
It also leaves a few propagated faults, like if a CAN device or an
analog switch fails, but those should be low probability.

To power off the other board, two lines must be driven from the
processor to U24 so a single stuck line cannot do this.

You could solve much of the aging issue by keeping the other board as
a cold standby.  Something like when board 1 comes up it turns off
board 2.  When board 2 comes up it listens for a while for board 1,
trying to message it over CAN, and it won't take over if it finds
board 1 is active.  You would want to power up the other board
periodically to test it, of course.  And you would need ground
commands to tell board 1 to let board 2 take over.  You do want
multiple ways to tell if the other board has failed before powering it
off.

Note that in this mode the active board's U24 holds both HW\_POWER\_OFF
and ACTIVE\_N asserted for the whole mission, under bias, which is the
worst case for radiation aging. U24 must still release when that board
fails, so the rad-tolerant part is strongly suggested for this mode.

This strategy would increase MTTF closer to 2, since a powered off
part generally ages much slower due to radiation compared to a powered
part, though this is part dependent.  It wouldn't be a clean takeover
since the MRAM contents wouldn't be synced, and some single events
could still take out both boards.

It is possible a corrupted FLASH or RAM on a board could put it into a
reboot loop that would keep powering off the other board.  FLASH is
ECC protected and MRAM is checksummed, so the probability of this is
low.

### TX Switch

The TX switch switches the TX antenna between board1 and board2.  It
uses the active line for board1 to do this.  The inactive board has
its TX sent to 50 ohms.  The ACTIVE1\_N lines controls the switch, so
that the antenna hooks to board 1 when active, and board 2 when
inactive.

### RX Switch

The RX switch switches the RX antenna between board1 and board2.  It
uses the active line for board1 to do this.  The inactive board has
it's RX sent to 50 ohms.  The ACTIVE1\_N lines controls the switch, so
that the antenna hooks to board 1 when active, and board 2 when
inactive.

### Dual Board Configurations

See the section in Board Configurations for information on what parts
to install for specific boards.

## Antenna Control

A small microprocessor, the antenna control processor (ACP), sits on a
SPI bus connected to the main CPU.  It's primary purpose is antenna
control.  It has two I2C busses that come out of J7, along with power
and ground.  The power for the external antenna board is powered from
3.3V\_IN to the power lines on J7 and may be turned on and off.

Resistors (R147, R151, R152, and R153) are in place with pullups to
the I2C lines.  See https://www.ti.com/lit/an/slva689/slva689.pdf for
details on setting these resistors.  These can be modified or removed
based upon what is required.

These I2C lines do not have any latch up protection.  If the antenna
board is off, it is possible that power can flow into the inputs of
the I2C device on the other end, depending on the capabilities of the
device.  Current is limited to about 6ma, so it's not a huge problem.
You can increase the I2C pull ups if the bus can handle it to reduce
that current.

There are also two ADC controllers connected to this processor that
have a separate connector, J10, for those outputs.  See the Extra ADC
section for more details.  Another I2C from the ACP goes to this, and
that I2C can optionally also go the PC104 connector.

Some GPIO lines and an I2C bus also go the PC104 from the ACP.

# Board Configurations

The board has a large number of options for configuration depending on
what parts are installed.

The rules for which parts are fitted for each option are in
BoardConfig.py.  FixupBOM.py and FixupPOS.py take the options given
below and produce the BOM and position files for that configuration
(see Design.md), and checks are done for invalid combinations.  To
see which parts a configuration fits, removes, or changes from the
schematic (useful for reworking a board), run:
```
  ./BoardConfig.py <options> -list
```
`./BoardConfig.py -help` lists all the options.  Without any options
the schematic's DNP settings are used as-is.  The `-fit`, `-omit`, and
`-value REF=VALUE` options override anything else, for things not
covered by an option.

Tables in this section show what needs to be populated or unpopulated
for different configurations.  "AS" means the boards share an
antenna, DA mean dual antennas where each board has its own antennas.
"x" means populate, blank means do not populate, and "o" mean
optional; in most cases you can use that line for different purposes.
A value means populate with that value instead of the schematic
value.

The tables are generated from BoardConfig.py; don't edit them by
hand.  After changing the rules, run `./BoardConfig.py -update-icd` to
regenerate them.  `./BoardConfig.py -check` checks that all the main
combinations of options are valid.

## Oscillator

The oscillator in place is a 3.2x2.5mm standard footprint.  The one in
the schematic is 0.5ppm, but more accurate ones may become available
from SiTime in the near future.  It has a clipped sine wave to CMOS
circuit, but that circuit can also take a normal CMOS input.  So
substitutions can be easily made.

## Antenna Control Processor

The entire ACP section can be removed with a BoardConfig.py option.

## Receive AX5043s

If you do not need all of the AX5043 receivers, they can be
individually removed with BoardConfig.py options.

## Diplexer

A diplexer is available that allows a dual band antenna to be used
instead of two single band antennas.  The loss is small (about .1dB)
and it works with dual-board fault tolerance and on a single board.

<!-- BEGIN BoardConfig diplexer -->
| Device | Separate AS | Diplexer AS | Both AS | Separate DA/Board0 | Diplexer DA/Board0 | Both DA/Board0 |
| ---    | ---         | ---         | ---     | ---                | ---                | ---            |
| R138   |             | board1      |         |                    | x                  |  |
| R124   |             | board1      |         |                    | x                  |  |
| C172   |             | board1      | board1  |                    | x                  | x |
| C112   |             | board1      | board1  |                    | x                  | x |
| L35    |             | board1      | board1  |                    | x                  | x |
| C129   |             | board1      | board1  |                    | x                  | x |
| L49    |             | board1      | board1  |                    | x                  | x |
| L44    |             | board1      | board1  |                    | x                  | x |
| R123   |             | board1      | board1  |                    | x                  | x |
| P25    |             | board1      | board1  |                    | x                  | x |
| P17    | x           | board2      | x       | x                  |                    | x |
| P15    | x           | board2      | x       | x                  |                    | x |
| R97    | board1      |             | board1  | x                  |                    | x |
| R98    | board1      |             | board1  | x                  |                    | x |
<!-- END BoardConfig diplexer -->

This is selected with `-antenna separate` (the default), `-antenna
diplexer`, or `-antenna both`.

You can install all these components and you can install a single
antenna on the diplexer output or two separate antennas, but you can't
do both at the same time.  R124 and R138 could be removed or added to
disconnect/connect the diplexer without changing the other components.
`-antenna both` does this: it fits everything except R124 and R138, so
the board comes up with separate antennas on P15 and P17.  Adding R124
and R138 (and disconnecting P15 and P17) switches it to the diplexer.

Note that on a board2 with shared antennas you always configure for
dual antennas, never for a diplexer.  The diplexer would be on board1
in this case.  You do not need the bleed resistor/inductor pairs on
board2 with a shared antenna, just on board1.

## Dual Board Fault Tolerance

The board number is selected with `-board 0` (single board), `-board
1`, or `-board 2`.  Add `-shared` on boards 1 and 2 if they share
antennas.

R91 and R93 tell the boards if they are board 1 or board2.  R206 and
R207 are the main serial port lines to the board 1 CPU.  You cannot
have two boards driving the same serial port lines, so these must be
removed for board2.  You can optionally hook board 2 to the PC104 on
different lines using R208 and R209 (`-board2-serial`).

<!-- BEGIN BoardConfig board-number -->
| Device | Board0 | Board1 | Board2 |
| ---    | ---    | ---    | ---    |
| R91    |        |        | x |
| R93    | x      | x      |  |
| R206   | x      | x      |  |
| R207   | x      | x      |  |
| R208   |        |        | o |
| R209   |        |        | o |
<!-- END BoardConfig board-number -->

The following are for the dual-board fault-tolerance configuration.
The lines may be used for other purposes on a board0, so they are
listed as optional; use `-fit` to fit the ones you need.  The U24
parts may be fitted on a board0 with `-dual-hw`.

<!-- BEGIN BoardConfig dual-board -->
| Device | Board0 | Board1 | Board2 |
| ---    | ---    | ---    | ---    |
| R157   | o      | x      |  |
| R160   | o      | x      |  |
| R193   | o      | x      |  |
| R211   | o      | x      |  |
| R224   | o      | x      |  |
| R226   | o      | x      |  |
| R228   | o      | x      |  |
| R230   | o      | x      |  |
| R192   | o      |        | x |
| R159   | o      |        | x |
| R223   | o      |        | x |
| R197   | o      |        | x |
| R227   | o      |        | x |
| R225   | o      |        | x |
| R231   | o      |        | x |
| R229   | o      |        | x |
| U24    | o      | x      | x |
| C198   | o      | x      | x |
| R108   | o      | x      | x |
| R101   | o      | x      | x |
| R82    | o      | x      | x |
| R103   | o      | x      | x |
| R132   | o      | x      | x |
| R104   | o      | x      | x |
| R233   | o      | x      | x |
| R92    | o      | x      | x |
| R234   | o      | x      | x |
| R53    | o      | x      | x |
| R235   | o      | x      | x |
| R185   | o      | x      | x |
| R191   | o      | x      | x |
<!-- END BoardConfig dual-board -->

The following is for the power off line on the receiving board.  It's
optional on board 0, but it would provide a way to power the board off
from a PC104 pin so another board could do it.  R221 must be installed
for the watchdog to work if the other parts are not installed.  You
should never install both R221 and U5 at the same time.  Use
`-power-off` to fit these parts on a board0.

<!-- BEGIN BoardConfig power-off -->
| Device | Board0 | Board1 | Board2 |
| ---    | ---    | ---    | ---    |
| U5     | o      | x      | x |
| R27    | o      | x      | x |
| R117   | o      | x      | x |
| R232   | o      | x      | x |
| C197   | o      | x      | x |
| R236   | o      | x      | x |
| R221   | o      |        |  |
<!-- END BoardConfig power-off -->

The following are for the antenna switches:

<!-- BEGIN BoardConfig antenna-switch -->
| Device | Board0 | Board1 AS | Board2 AS | Board1 DA | Board2 DA |
| ---    | ---    | ---       | ---       | ---       | ---       |
| R109   |        | x         |           |           |  |
| R128   |        | x         |           |           |  |
| C166   |        | x         |           |           |  |
| R105   |        | x         |           |           |  |
| R106   |        | x         |           |           |  |
| U34    |        | x         |           |           |  |
| C199   |        | x         |           |           |  |
| C141   |        | x         |           |           |  |
| R118   |        | x         |           |           |  |
| R133   |        | x         |           |           |  |
| C111   |        | x         |           |           |  |
| U31    |        | x         |           |           |  |
| C186   |        | x         |           |           |  |
| P26    |        | x         |           |           |  |
| U33    |        | x         |           |           |  |
| C185   |        | x         |           |           |  |
| P24    |        | x         |           |           |  |
| R96    | x      |           | x         | x         | x |
| R107   | x      |           | x         | x         | x |
| R97    | x      | x         |           | x         | x |
| R98    | x      | x         |           | x         | x |
<!-- END BoardConfig antenna-switch -->

Instead of removing all the blank items below R109, you can simply
remove R109 and it will cause the board to be permanently connected to
the main antenna ports (P15 and P17, or the diplexer configuration).
This leaves in many single points of failures and has slightly more
loss, so it should only be used for testing.

### Shared Antennas

See Dual Board Fault Tolerance

Note that ACTIVE1\_N is used to choose which board is connected to the
antennas.  The inactive board is terminated with 50 ohms, but the chip
cannot take a lot of power for very long, so the inactive board should
not transmit.

### Separate Antennas or Single Board

See Dual Board Fault Tolerance above for details.

## CAN

If the board is not on one of the ends of the CAN bus, the ends will
need termination and the terminators need to be removed from this
board.  Remove the termination resistors (R50, R51, R89, R90). You can
also remove capacitors C48 and C120 in this case.  There are
BoardConfig.py options for this.

The CAN bus transceivers do not need latch up protection the CAN
transceivers are designed to not affect the bus when turned off.
They can be removed if CAN is not being used.  It does mean that each
board in a dual board configuration needs a separate CAN address.

If not needed, the whole CAN bus transceiver circuit can be removed.

## GPIOs and I2C to the PC104

All GPIO connections to the PC104 have resistors connecting them to
the bus and they are on analog switches.  This allow a user to choose
which lines are connected.  These also facilitate moving the lines to
a different pin.  The I2C connection from the ACP also has zero ohm
resistors and a bus switch.

The GPIOs are:

* PC104\_GPIO1 - Hooked to GPIOA[0] on the TMS570.  It is interrupt
  capable and can be used as an input or output.  Reset condition is
  pulled down in the TMS570.

* PC104\_GPIO4 - Hooked to GPIOB[1] on the TMS570.  It is interrupt
  capable and can be used as an input or output.  Reset condition is
  pulled down in the TMS570.

* PC104\_GPIO7 - Hooked to PA26 on the ACP.  This is interrupt
  capable.  Reset condition is programmable.  This may also be used as
  an ADC input.

* PC104\_GPIO8 - Hooked to PA16 on the ACP.  This is interrupt
  capable.  Reset condition is programmable.  This may also be used as
  an ADC input.

The GPIO 1 and 4 lines go through an analog switch for latch-up
protection and for active/standby handling.  The TMS570 output
PC104\_GPIO14\_EN must be activated to connect them to the PC104
connector.

The GPIO 7 and 8 lines go through an analog switch for latch-up
protection and for active/standby handling.  The ACP output
PC104\_GPIO78\_EN must be activated to connect them to the PC104
connector.

The I2C connection from the main processor does not have resistors,
but it does have an analog switch on the lines.

Depending on what you need, the analog switches can be removed.  Even
in single board configuration, though, they should generally be left
in for latch up protection.

## Directional Coupler

A directional coupler provides forward and reverse power measurement
on the transmitted RF signal.  It is not terribly accurate, but good
enough to know if something is wrong with the antenna.

If you don't need this, it can be removed, but it requires board
rework.  It doesn't have a significant amount of loss.  You could
remove the ADL5501 power measurement devices, remove R141, and replace
R198 and R199 with 50 ohm resistors.

By default the coupler reads forward and reverse power.  It might be
more accurate reading reverse power to read forward power directly
from the line and provide a more accurate termination on the forward
power out of the coupler.  (If the termination of the forward power
measurement out of the coupler is not accurate, you get reflection
from the forward power into the reverse power.  This affects the
reverse power measurement and cannot be directly compensated for in
software because the affect depends on the phase of the forward and
reverse signals.)

To read the power this way, change R199 to an accurate 50 ohm resistor,
add R134, and remove R141.

This is selected with `-coupler standard` (the default), `-coupler
forward`, or `-coupler none`.

<!-- BEGIN BoardConfig coupler -->
| Device | standard | forward | none |
| ---    | ---      | ---     | ---  |
| U28    | x        | x       |  |
| U29    | x        | x       |  |
| R141   | x        |         |  |
| R134   |          | x       |  |
| R198   | x        | x       | 50Ω |
| R199   | x        | 50Ω     | 50Ω |
<!-- END BoardConfig coupler -->

## Transmit Output Selection

The transmit AX5043 has two outputs, each with its own class E output
network:

| Output       | Network                         | Jumper to PA | Connector |
| ---          | ---                             | ---          | ---       |
| Single-ended | L48, C155, L50, C202, L52, C204 | R240         | P7 |
| Differential | L20-L25, C88-C92                | R102         | P6 |

Use `-tx-se` and `-tx-diff` to fit an output's network; if neither
is given, only the single-ended output (ANTP1) is fitted.  The
output chosen with `-pa-drive se` or `-pa-drive diff` drives the PA
through its jumper.  If `-pa-drive` isn't given, the single-ended
output drives the PA if it is fitted.  With only `-tx-diff`, the
differential output drives the PA through R102, the single-ended
network is not fitted, and R72 terminates ANTP1.  L24/L25 are only
fitted with the differential network.

The single-ended output has about 1.5dB less drive than the
differential output, which still leaves plenty for the PA.  Firmware
must select the output that drives the PA.

## Off Board Upconversion or PA

The PA drive output can be taken off board instead of driving the PA.
Its jumper (R240 or R102) is removed and its U.FL connector (P7 or
P6) is fitted.  Then you can run a cable to another board.  You can
upconvert to a different frequency or provide a different power
amplifier.  Use `-tx-offboard` for this.

With `-tx-offboard` nothing drives the PA, so the PA and the
transmit-only parts after it are removed: everything on the
Power_Amp sheet, plus R107, R98, P15 and the diplexer's TX arm (R124,
L44, L49, C129).  With `-shared` the output parts are kept, since on
board 1 they carry board 2's transmitter and on board 2 P15 is the
cable to board 1.  Use `-keep-pa` to keep the PA and its output parts
fitted anyway.

Both transmit outputs can be fitted with `-tx-se -tx-diff`.  The one
not driving the PA goes off board on its connector, for a second PA
or the ability to transmit on two different frequencies.  For
example, `-tx-se -tx-diff` drives the PA from the single-ended output
and brings the differential output out on P6, and adding
`-pa-drive diff` swaps them.  With `-tx-se -tx-diff -tx-offboard`
both outputs go off board, on P7 and P6.  C200 and C203 are unvalued
spots for tuning the single-ended network.

## Backup Transmitter

The fourth receive AX5043 has it's single-ended output connected to an
optional external connection to another board.  This can be used for a
second transmitter for fault tolerance or transmitting at a second
frequency.

To use this, remove R62 and add the output network (L47, C154, L51,
C207, L53, C206) and P23.  C201 and C205 are unvalued spots for
tuning.  Use `-backup-tx` for this.

<!-- BEGIN BoardConfig offboard-tx -->
| Device | default | -tx-offboard | -tx-diff | -tx-diff -tx-offboard | -tx-se -tx-diff | -tx-se -tx-diff -pa-drive diff | -tx-se -tx-diff -tx-offboard | -backup-tx |
| ---    | ---     | ---          | ---      | ---                   | ---             | ---                            | ---                          | ---        |
| R240   | x       |              |          |                       | x               |                                |                              | x |
| P7     |         | x            |          |                       |                 | x                              | x                            |  |
| R72    |         |              | x        | x                     |                 |                                |                              |  |
| L48    | x       | x            |          |                       | x               | x                              | x                            | x |
| C155   | x       | x            |          |                       | x               | x                              | x                            | x |
| L50    | x       | x            |          |                       | x               | x                              | x                            | x |
| C202   | x       | x            |          |                       | x               | x                              | x                            | x |
| L52    | x       | x            |          |                       | x               | x                              | x                            | x |
| C204   | x       | x            |          |                       | x               | x                              | x                            | x |
| R102   |         |              | x        |                       |                 | x                              |                              |  |
| P6     |         |              |          | x                     | x               |                                | x                            |  |
| L20    |         |              | x        | x                     | x               | x                              | x                            |  |
| L21    |         |              | x        | x                     | x               | x                              | x                            |  |
| L22    |         |              | x        | x                     | x               | x                              | x                            |  |
| L23    |         |              | x        | x                     | x               | x                              | x                            |  |
| C88    |         |              | x        | x                     | x               | x                              | x                            |  |
| C89    |         |              | x        | x                     | x               | x                              | x                            |  |
| C90    |         |              | x        | x                     | x               | x                              | x                            |  |
| C91    |         |              | x        | x                     | x               | x                              | x                            |  |
| C92    |         |              | x        | x                     | x               | x                              | x                            |  |
| L24    |         |              | 100nH    | 100nH                 | 100nH           | 100nH                          | 100nH                        |  |
| L25    |         |              | 100nH    | 100nH                 | 100nH           | 100nH                          | 100nH                        |  |
| R62    | x       | x            | x        | x                     | x               | x                              | x                            |  |
| L47    |         |              |          |                       |                 |                                |                              | x |
| C154   |         |              |          |                       |                 |                                |                              | x |
| L51    |         |              |          |                       |                 |                                |                              | x |
| C207   |         |              |          |                       |                 |                                |                              | x |
| L53    |         |              |          |                       |                 |                                |                              | x |
| C206   |         |              |          |                       |                 |                                |                              | x |
| P23    |         |              |          |                       |                 |                                |                              | x |
<!-- END BoardConfig offboard-tx -->

## Off Board Receive Input

Several places are available to inject a receive signal.  This could
be used for an external shared antenna or downconversion from a higher
frequency.  These are all U.FL connectors that can be populated or
directly soldered on to.

* P19 - This injects a signal into the LNA.  Remove C102, C103, and
  L28 to use this.
  
* P20 - This injects into the filter after the LNA.  To use this,
  remove R69.
  
* P8 - This injects straight into the RF splitter, bypassing the
  filter.  To use this, remove C132, L43, and L42.

These are selected with `-rx-in lna`, `-rx-in filter`, or `-rx-in
splitter`.

In addition, each AX5043 has a coupling capacitor and a U.FL
connector, so it's possible to inject receive into each individual
AX5043 separately.  Use `-fit` and `-omit` for these.

## Off Board Output To a Receiver

The fourth receive AX5043 can also be disabled for receive and it's RX
input routed to another board.  For this, add P12 and remove C67
(`-rx4-out`).

<!-- BEGIN BoardConfig offboard-rx -->
| Device | default | -rx-in lna | -rx-in filter | -rx-in splitter | -rx4-out |
| ---    | ---     | ---        | ---           | ---             | ---      |
| P19    |         | x          |               |                 |  |
| C102   | x       |            | x             | x               | x |
| C103   | x       |            | x             | x               | x |
| L28    | x       |            | x             | x               | x |
| P20    |         |            | x             |                 |  |
| R69    | x       | x          |               | x               | x |
| P8     |         |            |               | x               |  |
| C132   | x       | x          | x             |                 | x |
| L43    | x       | x          | x             |                 | x |
| L42    | x       | x          | x             |                 | x |
| P12    |         |            |               |                 | x |
| C67    | x       | x          | x             | x               |  |
<!-- END BoardConfig offboard-rx -->

## USB

The entire USB sheet can be removed if no support for USB is required
(`-no-usb`).

## Other Parts

Anything you don't need, MRAM, RTC, the ACP, etc. can be removed if
you don't need it, using `-omit`.

For flight boards, `-no-leds` removes all the LEDs and their
resistors.

# System Interfaces Description

This section defines the interfaces used to interact with the PacSat
AFSK board.

All connections to the CSKB connectors H1 and H2 can be moved to
different pins as required.

All I/O runs at 3.3V.

## PC104 Connector

In normal operation, most power signals come in/out of the PC104
connector.  Though referred to as PC104; it only uses the physical
connector that PC104 uses.  It does not implement an actual PC104 bus.
It actually consists of two 52-pin connectors, H1 and H2, where H1 is
the bottom connector (furthest from the top board edge) and H2 is the
top connector (right by the top board edge).

Pin 1 of the connectors is at the bottom left of each connector.

See the PC104\_IO page of the schematic for locations of the
connections.

### Power

The board requires external +5V and +3.3V.  External power interfaces
have inductors and capacitors to regulate surge at startup.

The default power pins are the ones defined by the CubeSat KitBus
standard.

  - 5V\_p - +5V that is always present when the satellite is powered.
    The board has a 0 ohm resistor that must be populated to get power
    from these pins.

  - 3V3\_p - +3.3V that is always present when the satellite is powered.
    The board has a 0 ohm resistor that must be populated to get power
    from these pins.

  - GND

A power disable, named HW\_POWER\_OFF[12]\_N, can be used to disable
power on the board.  There are two different ones for to allow for two
different boards.  If stand-alone, use HW\_POWER\_OFF1\_N.  If this is
pulled low, all power zones but +5Vext will be off.  This is pulled
high on the board, so it does not have to be driven.  This is part of
the dual-board controls, but in a simplex situation it can be used to
externally control power on the board.

### VBAT

Though not used for power, the VBAT\_p lines are run onto the board
and through a resistor divider so the CPU can monitor the voltage on
the battery bus on the power supply.  R126 must be populated to do
this.  This is run through a 19:1 resistor divider, so 52V on the
input should result in around 2.7V into the VBAT CPU ADC, and should
be safe up to 62V.

### CAN Bus

The board has two CAN busses, CANA and CANB.  External entities use
these to supply control and telemetry information.  The board can send
control information to other boards over this.

This interface is only capable of CAN 2.0A and CAN 2.0B, it cannot do
CAN FD or CAN XL.  It is thus limited to 8 byte data packets, though
protocols exists to do multi-packet messages.  The pins are:

  - CAN[AB][+-] - CAN bus signals.
  
On power down the CAN transceivers go high impedance so the bus is
still operational.

### I2C

An I2C bus is wired to the CSKB.  By default the main processor is
hooked to this, and there are pull ups in the processor, but there are
also external DNP resistors in case these need to be adjusted.

The default pins for this are chosen as defined in "Standardization
Approaches for Efficient Electrical Interfaces of CubeSats" at
https://www.researchgate.net/publication/354837502_Standardization_Approaches_for_Efficient_Electrical_Interfaces_of_CubeSats?enrichId=rgreq-3c8f3f7a94bf0ca750dcd71e69db6025-XXX&enrichSource=Y292ZXJQYWdlOzM1NDgzNzUwMjtBUzoxMDcxODgzMjE0NjYzNjgxQDE2MzI1NjgyODEyNzE%3D&el=1_x_2&_esc=publicationCoverPdf

These can be electrically removed from the bus by a signal from the
processor (PC104\_I2C\_EN\_N) with a TMUX2821 device.  See the design
document for details.  The pins are:

  - PC104\_I2C\_SDA, PC104\_I2C\_SCL
  
Another I2C can optionally come from the antenna control processor,
too, through a TMUX2821 analog switch, which is connects to the PC104
bus with the PC104\_GPIO78\_EN line.

The enables and TMUX2821 are designed so that in a dual-board
situation only one device drives the bus, and they will go high
impedance when powered down to avoid latch up issues.

### Serial

The main serial device on the TMS570 processor runs to PC104\_TX and
PC104\_RX.  These same pins run to the USB device on the board, so if
you have USB plugged in, you cannot use these pins.  In the normal
configuration, these pins go through the power supply to the umbilical
cord.  These pins have serial resistors for latch-up protection.

For board 2, you need to remove R206 and R207 so that both boards are
not connected to the same pins.  You can optionally install R208 and
R209 to move them to different pins.

The LIN serial device on the TMS570 processor runs to PC104\_TX2 and
PC104\_RX2.  This provides a serial port for communicating with
something else in the system.  Like I2C, this can be removed from the
PC104 connector with PC104\_SER\_EN for supporting other uses for
those pins or active/standby on the LIN serial port.  These may also
be used as GPIO pins.  These are connected through a TMUX2821 device
for the enabling and latch up protection.

### GPIOs and ADC

Two GPIOs run from the CPUs to the PC104 connectors.  They can all be
either inputs or outputs; they are tristate by default.  There are
other lines that provide I/O functions, to.

The pins are:

  - PC104\_GPIO[1,4] - These pin can cause an interrupt to the CPU.  The
    rest of the pins cannot cause interrupts.  These are enabled on the
    PC104 with the PC104\_GPIO14\_EN line.
    
  - PC104\_ABF0\_N - Used to monitor the ABF lines, cannot do interrupts.
  
  - PC104\_TX2 and PC104\_RX2 may also be configured as GPIO lines if
    necessary.  These are enabled on the PC104 with the PC104\_SER\_EN
    line.
  
The board does not have a dedicated safe mode input or output, but one
of the GPIO pins can be assigned to that function.

In addition, two GPIOs run from the antenna controller to the PC104
connector.  These are

  - PC104\_GPIO[7-8] - GPIO or ADC.  These are enabled on the PC104
    with the PC104\_GPIO78\_EN line.  These can generate interrupts.

See the schematics for the antenna controller for details on how these
are wired.

All these lines are latch up protected using TMUX2821 devices to allow
recovery from a latch-up and to allow dual-board operation.

### PC104\_UMBILICAL\_ATTACHED\_N

A line runs from the USB chip on the board that will pull down this
line if the USB chip is powered.  This runs to the processor, but it
also runs to the PC104 connector to allow other boards to know if the
umbilical is attached, or to allow other boards to drive this as a
wired-NOR.

If another board monitors this, it should provide its own latch-up
protection and a weak (100k) pullup.  The main CPU may be disconnected
from this line so it needs an external pullup in that case.

In a dual-board configuration this allows both processors to know if
an umbilical is attached anywhere.

The processor uses this to know if the satellite is connected to an
"umbilical", a device for configuration and programming, while in
flight configuration.

This is an wired-NOR driven by the USB chip (if it is configured to do
so) if a USB cable is plugged in.  It can be driven by and external
device on the PC104 if necessary, and the main processor may drive it
if it has another way to detect umbilical attached.  Or the main
processor may monitor it.  The pull up for this is in the CPU when the
CPU is driving or monitoring it.  It is latch-up protected on this
board.

Note that if Q9, the transistor that pulls
PC104\_UMBILICAL\_ATTACHED\_N low, is left in, radiation aging on that
transistor generally happens much faster than other parts and it tends
to fail with a short.  Devices that use this should monitor the
RBF/ABF and only use PC104\_UMBILICAL\_ATTACHED\_N if RBF/ABF says the
spacecraft is not in flight.  If not using the USB for an umbilical,
Q9 should be removed.

### Dual Board Controls

This is considered an internal interface between two PacSat boards,
used for fault tolerance.  Even though it runs over the CSKB
connector, it's not exactly an external interface.

Some of these, namely FAULT1 and PRESENCE1\_N, might be useful for
monitoring the board.  See the design document for details.

The signal for this are:

  - HW\_POWER\_OFF[12]\_N - Input to board, pulling this low causes
    the power to be disabled on board<n>.  board<n> pulls this high.
    If driven, it should be open drain or open collector.  Be careful
    not to glitch this line.

  - PRESENCE[12]\_N - The board is physically present.  This must be
    pulled high weakly on the entity reading this value, it is pulled
    low by a 2.2k resistor on board<n>.
    
  - ACTIVE[12]\_N - board<n> is asserting that it is active.  This is
    pulled high on board<n> and will be driven low by board<n> when it is
    active.
    
  - FAULT[12] - Output from board<n>, the processor is reporting an
    error, an open drain output that must be pulled up to read.
    Positive logic (high is fault), open drain.  If the board is
    turned off, FAULT will not be pulled low.

The ACTIVE and HW\_POWER\_OFF dual-board controls are latch up
protected with open drain buffers, so can only work one way.  If used
for a different purpose, be aware that FAULT and OTHER\_PRESENCE
inputs are not latch up protected.

### PC104 Pin Disconnects

Almost all lines on the PC104s can be disconnected for functions that
are not used.

FAULT1, FAULT2, PRESENCE1\_N, PRESENCE2\_N ACTIVE1\_N, ACTIVE2\_N,
HW\_POWER\_OFF1\_N, HW\_POWER\_OFF2\_N - Remove the appropriate
resistors R157, R159, R160, R192, R193, R197, R211, R223, R224, R225,
R226, R227, R228, R229, R230, and R231.

CANB+, CANB- - Remove U22, R89, and R90

CANA+, CANA- - Remove U14, R50, and R51

PC104\_I2C\_SDA, PC104\_I2C\_SCL - Remove U32

PC104\_I2C\_SDA2, PC104\_I2C\_SCL2 - Remove R215 and R216.

PC104\_GPIO1 - Remove R220

PC104\_ABF0\_N - Remove R148

PC104\_GPIO4 - Remove R219

PC104\_GPIO7 - Remove R218

PC104\_GPIO8 - Remove R217

CPU\_TX - R206 and R208 connect this to one of two different PC104
pins.  The default is H2-21 (R206), which is the default UART pass
through from the power supply.  It can also be hooked to H2-19 (R208)
for board 2.  These should be 330 ohm resistors for latch up
protection.

CPU\_RX - R206 and R208 connect this to one of two different PC104
pins.  The default is H2-22 (R207), which is the default UART pass
through from the power supply.  It can also be hooked to H2-20 (R209)
for board 2.  These should be 330 ohm resistors for latch up
protection.

PC104\_TX2, PC104\_RX2 - Remove U38

VBAT\_p - Remove R126

## USB

The board has a USB type C connector that can be used for serial
interfaces and power.  If USB is plugged in there, it can supply power
to the board through USB.  On power up it will not power the rest of
the board, you must turn on (set to 1) GPIO9 on the USB serial chip
U44 to turn on power to the rest of the board.  A tool named cygpio is
available in PacSatSw git repository under the hostutils directory
that can do this.

On version 3 boards, when powering from USB and GPIO9 is not enabled,
some power leaks through on +5V.  This is expected and doesn't hurt
anything (see the Design.md document for details).  +3.3V will not be
powered, though, which is the main goal.  This is fixed on later
boards.

On version 4 boards the USB port is raised and faces down instead of
to the left of the board.  This is so the USB port can be used as an
umbilical.  This is very tight with J7, though, so most normal USB-C
cables won't fit.  You can get right-angle connectors that are not as
long, or you could possible trim a standard USB-C cable to fit for
bench use.

Setting GPIO3 on the USB chip to 1 disables the hardware watchdog,
which is useful when programming the board with JTAG.

GPIO2 on the USB chip will pull the reset line low if set to 1.

GPIO17 is designed to be an umbilical attached signal to the main CPU
as described in the PC104\_UMBILICAL\_ATTACHED\_N section.  It is
normally programmed to always be asserted when the USB chip is
powered, but this can be changed in the USB chip programming.

On version 3 boards, when USB is not powered, the main 5V power will
pull up the inputs to the MOSFETs, turning them off, thus not powering
the USB section.  On version 4 and later boards an ideal diode
provides the same function.

You can power the board through the PC104 and use the USB at the same
time.  But if you do this, you must *not* turn on GPIO9 or it will
connect the two power domains together.

If the proper resistors are attached, the ones from 5V\_IN and
3.3V\_IN to the PC104, this can be used to power other boards through
the PC104.

Both 3.3V and 5V are provided from USB.  In all cases the USB
converter chip is powered by the USB +3.3V converter U48, so you
cannot remove that and use USB.

The board needs at least 1A for normal operation.  It's not configured
to negotiate that or check it, so if using USB for power you must make
sure the USB port it's plugged in to can supply that much power.
Burning the antenna release can draw up to 2A; the 3.3V power
converter for USB and the control transistors cannot supply that much
power, so you cannot use that function with USB power.  It might work
for a little bit, but it's risky.

The USB provides two serial ports, the first for the main CPU and the
second for the antenna control processor.  Note that the main CPU
serial port also runs to the PC104 as discussed in the Serial section,
you cannot use the PC104 serial connection if USB is plugged in.

The main purpose of this connector is ease of development, though it
could be used as an umbilical cord connection.  On version 4 and later
boards the USB connectors is raised and oriented so you can plug in a
USB cable when the board is in the satellite.

## Antenna Control

The antenna control connector J7 is a Harwin G125-MH11005L1P 10-pin
connector, a 1.25mm male pitch latch connector.  It would mate with a
G125-2041096L0 housing, with something like a G125-FC11005L0-0150F
cable, or equivalent.  Harwin has several cable assemblies with 5+5
position female DIL latch connections.

You can build your own cable.  You would need the G125-2041096L0
housing, pins are G125-0010005 (for 26 AWG), G125-0020005 (for 28-32
AWG).  You will need two tools, the crimper (Z125-900, which is quite
pricey) and insertion tool (Z125-902).

It is possible to not use the connector and instead just solder wires
directly to the PCB.  In that case, two holes are provided to allow
a 2.4mm Tefzel ETFE zip tie to provide strain relief for the wires.

Pinout is:

* 1 - +3.3V to the antenna controller

* 2 - I2CA SDA (ACP pin 24)

* 3 - Ground

* 4 - I2CB SDA (ACP pin 20)

* 5 - Ground

* 6 - +3.3V to the antenna controller

* 7 - I2CA SCL (ACP pin 1)

* 8 - I2CB SCL (ACP pin 19)

* 9 - Ground

* 10 - Unused, add R162 to connect to ACP pin 19 (PA23).

Note that many of the lines out of the ACP are multi-purpose, so other
configurations may be possible.

These lines are *not* latch up protected; that protection must be
provided on the external board.

## Extra ADC

Another Harwin G125-MH11005L1P 10-pin connector, J10, is available on
the bottom left of the board.  It has 5 ADC connections on pins 6-10.
These each have a 4.7k pullup resistor on them.  Pins 1-5 are
connected to ground through individual zero ohm resistors.

The J10 lines have a 1k series resistor between the measurement point
and the ADC inputs for short-circuit protection and for filtering the
signals.

It's possible to solder a cable directly to the holes and not use a
connector.  This is a through-hole connector for that reason.

These ADCs can be used for any purpose, thermistors for temperature
measurement, external voltage measurements, etc.  It is designed for
small value thermistors.  Other uses may require adjusting the high
side resistances or the ground side resistors.  See the Design
document (ADC section) for details.

A cable could be run over to the slot above it and the same strain
relief used for the antenna control can be used for this cable, too.

## RF Connections

### Main Connections

The Version 3 and later boards have an MMCX connector, P15 for
transmit and P17 for receive for connecting to the antennas.  The
receiver has significant filtering above 160MHz; you can transmit and
receive simultaneously with nearby antennas without issues.

Version 3 boards also two U.FL connectors, P23 for transmit and P24
for receive (not populated by default), that can also be used for
antenna connections.  Version 4 boards have this removed due to space
constraints.

Version 3 boards have U.FL connectors on board 1 for connecting to
board 2.  On version 4 and later these are MMCX.

Version 2 boards have two U.FL connectors, P15 for transmit and P17
for receive, for antenna connections.

### Diplexer

In addition, a single antenna can be shared by the transmitter and
receivers using the diplexer on the board.  You must add the
components; they are not installed by default.  The receiver has
sufficient filtering to avoid transmit at 440MHz from affecting
reception.  The RF input and RF output connectors can be removed in
that case as well as the bleed-off inductors on the RF input and
output.  This option has minimal loss on transmit and receive.

Due to how close the MMCX connectors are to the board, you cannot use
the diplexer on version3 boards; the traces had to be cut to keep them
from shorting with the connector.  It is available on version 4 and
later boards.

### Other RF connections

All boards have various U.FL connectors (not necessarily populated on
Version 3 and later boards) on the bottom of the board.  These are
mostly used for isolating and testing circuits.  However, they could
be used for bringing out or injecting signals.  For instance:

* If you wanted to be able to receive 160MHz or below on an external
  board, you could disable or remove one of the AX5043s and route it's
  RF splitter output to another board.  There are obvious places for
  doing this.  There is a build option to always have power to the
  LNA so this is available even when the board is disabled.

* If you wanted to bring in your own receive signal, there are obvious
  places for that.  This could be used, for instance, if you have an
  external downconverter to hook to the board and you didn't need the
  filtering and/or LNA.

* If you wanted to route the output of the AX5043, or the direct
  output of the PA, to another board.  This could be used for an
  external amplifier or and external upconverter.  In addition, the
  single-ended output of the transmit AX5043 is also available on a
  U.FL connector.
  
* AX5043 RX 4 has a connection to it's single-ended antenna output
  so it could be used as a transmitter.  Parts would have to be done
  on another port to handle amplification and filtering.
  
U.FL connectors are probably not flight worthy.  The black ones may
be, but that would require some analysis, and they would need to be
epoxied down.  You could solder a coax directly to the U.FL connector
pads and epoxy down the cable.

# Programming and Debug Interfaces

The board has two main interfaces for programming and debugging: A
JTAG interface and a serial port interface.

The JTAG is the primary programming interface, though capability to
program the device can be done over the serial port.

A reset line is run to USB GPIO\_2 so the USB chip can use that pin to
reset the main CPU.

To support programming the ACP over the serial ports, the SPI select
line to the ACP will cause the ACP to start the BSL (Bootstrap Loader)
if pulled low when the ACP powers up.  Without custom programming, the
BSL uses the serial port.  The ACP can also be custom programmed to
load the software over the SPI port.

The main CPU can also be programmed over the serial port.  This can be
done from USB, or Lines H2-21 (CPU\_TX) and H2-22 (CPU\_RX) from the
PC104 can be used to do this, generally as a pass-through for an
umbilical cord from the power supply.  If the bootstrap loader is on
the main CPU and the RX line is pulled high for 5 seconds when the
main CPU powers up, it will go into boostrap mode.

## JTAG

An ARM standard 10-pin JTAG header is provided on one edge of the
board (Version 3) or by the main CPU (version 4), as described at
https://software-dl.ti.com/ccs/esd/documents/xdsdebugprobes/emu_jtag_connectors.html

To use the JTAG interface, the watchdog timer must be disabled or the
processor will be continuously reset.  The USB interface GPIO_3 can be
set to 1 to disable the watchdog timer.

## LP-XDS110 JTAG/Serial Debug Probe

TI sells the "XDS110 LaunchPad Debug Probe", part number LP-XDS110,
that is an inexpensive programming interface that can do JTAG.

See the Design document for details.

# CAN Bus Messages

TBD

# Heat Sink for the Power Amplifier

The power amplifier has heat sink (or spreader) mounting on the bottom
of the board.  The PA is designed to transfer the heat that way,
according to the data sheet.

Note that all dimensions are given as viewed from the top side of the
board with the PC104 connector facing up.

There is space and mounting holes for a 25.8mm by 11.6mm heat sink.
Mounting holes are M1.6 sized PTH centered 2.25mm from each edge.  The
idea is to have a flat copper plate of that size.

The mounting hole centers are 21.3mm apart horizontally and 7.1mm
apart vertically.

Near the center of the plate mount a small block of copper as a
pedestal to extend down from the plate to the circuit board under the
PA.  The PA has an open copper area for this.  This area is 3.5mm x
3.5mm.  Its right edge is located 13.835mm from the right side of the
plate and the left edge is located 8.465mm from the left side of the
plate.  The top of the area is 3.98mm from the top of the plate and
4.12mm from the bottom of the plate.

The copper plate will need standoffs or bosses that are slightly
higher than the pedestal just mentioned so that there is no stress put
on the board.  A low-outgassing thermal pad or thermal epoxy can fill
up the space between the pedestal and the PA base.  It would be best
to machine all of this out of a single piece of copper.  If that's not
possible the pieces can be soldered together.

The copper plate can be attached with a copper braid or foil to the
edge of the spacecraft to transfer heat there for radiation.

This heat sink is definitely required.  There is already a large
ground area on the bottom and on all layers around the PA for cooling,
but testing has shown it is not enough with air, so in vacuum it is
not expected to be enough.  Testing has shown that heat moves out of
the PA through the vias faster than the PA generates it, so that is
good.  At worst case it needs to dissipate around 2W of heat. (The PA
is powered but no signal is transmitted.  When a signal is being
transmitted at full power, most of the power is being sent and only
around 0.5W is being dissipated by the PA.  It may also be possible to
reduce the quiescent current drawn by the PA by modifying the Iref
current using the DAC on a Version 3 or later board.

It would also be possible to connect the top of the chip via some type
of riser to the shield to provide additional radiation surfaces for
the PA.  Experience has shown that most of the heat goes to the bottom
of the chip and not to the top, but it could help a little.

On Amazon you can search for "copper flat bar" to find suitable
material.  The PA is 0.85mm tall, the shield is 2.54mm, leaving 1.69mm
(.067") of space between the shield and the PA.  A 1/16" (.0625) will
probably work for a connection from the PA to the shield, though it
might be a tad too thick.  It could be sanded a bit, but you want
to use thermal epoxy or a thermal pad just like on the bottom.

You would probably want a 1/8" (3.175mm) thick bar for the heat sink
on the bottom and 1/8" for the 3.5mm x 3.5mm pedestal.  You will need
the standoffs or bosses slightly taller, 3.3mm, to not put any
pressure on the pad of the PA.  Then the heat sink. 11.6mm x 25.8mm,
with 2mm holes for the screws.  Note the size of the heat sink is a
minimum size, it can be larger as long as it doesn't interfere with
anything else.  Bar stock tolerance is probably around 0.1mm, so you
might need to adjust things a bit.  Milling a custom design would be
better for heat transfer and for tolerances.

The board is ~1.6mm thick, you have 3.175mm for the plate, 3.3mm for
the standoff, and 0.3mm for each top and bottom washer, and 1.3mm for
the nut.  That totals to about 10mm, but you want a little slack.  You
can find M1.6 x 12mm stainless steel screws on Amazon along with nuts
and washers that should work to fasten down the heat sink.  Nuts
should be staked after torquing with a low-outgassing epoxy, since
flight fasteners need a locking feature and lock nuts are hard to find
at M1.6.

There is one part, thermistor TH4, that is located under the heat
sink.  It is there to best measure the heat, but be careful not to
short it with the heat sink.  Using the given instructions should be
sufficient, but the heat sink will need at least 1mm clearance over
the board.

# Various notes for software design

## AX5043

Use pull-downs in the TMS570 on the IRQ inputs for any AX5043 that is
powered off so the CPU doesn’t see floating interrupts.

## Watchdog

Toggle FEED right at startup, before any long checks.

After that, toggle it at least every 500 ms.

## Power Supply

SSPA\_VCC has a latch-off circuit breaker.  SSPA\_POW\_GOOD is a power
good signal: if it is low while PA\_PWR\_EN is asserted, the limiter
has tripped.  Toggle PA\_PWR\_EN to reset the limit after a fault.
The antenna power (ANT\_POW\_GOOD) works the same way, but its
enable is driven by the antenna control processor.

Only power SSPA\_VCC while transmitting.

The ILM lines from the current limiters on SSPA\_VCC, +3.3V, and the
antenna power go to various ADCs.  You should monitor those for power
usage.  Antenna power goes to an ADC on the antenna control processor,
so it must be powered to read it.

## Active/Standby

Periodically power up the other board to check it’s still working. The
fault tolerance section already describes this.

The RF power switch has a delay to keep it from switching immediately
when the power is shut off.  When powering off another board that
might be transmitting, a 10ms delay is required before transmitting to
avoid transmitting while the RF switch changes.  The RF switch cannot
be switched while RF power above 20dBm is going through it.

## ACP

The main CPU holds the ACP’s SPI chip-select high when the ACP powers
up, so it boots normally rather than entering the bootloader.

## Misc

The RTC trickle charger should be off.

The I2C bus is only connected to the external bus while the CPU is up,
using the CPU’s internal pull-ups.

MRAM should be checksummed.

To power off the other board, you must drive both
OTHER\_HW\_POWER\_OFF1\_N and OTHER\_HW\_POWER\_OFF2\_N low. Write the
output data register high before switching the pins to outputs to
avoid glitching the lines.

The I2C interface to the EPS is a single one so subject to a single
failure if that is the only communication interface to the EPS.
Before reporting a failure, try to recover the bus: toggle
PC104\_I2C\_EN, and clock SCL nine times to release a device that is
holding SDA low.

In a dual board configuration, if the EPS has a single communications
channel over I2C and its watchdog is fed over that channel, this
creates a problem.  If the active board can't reach the EPS (U32
failed open, I2C peripheral dead, etc.) but is otherwise working, the
EPS watchdog will power cycle the satellite, the same board will come
up active, hold the other board off again, and the satellite will loop
forever even though the other board is good.  To avoid this, keep a
count in MRAM of boots since the last successful EPS I2C transaction.
Clear it on any successful transaction.  If it reaches some limit (3,
for instance), the board should stop holding the other board off and
let it become active.  The new active board should hold the old one
off, which also takes the old board's U32 off the I2C bus.  This is
general really for any issue, not just I2C.  It would be better to
have the EPS communicate using the dual CAN busses, if possible.  Hold
the number of kill decisions in MRAM and use that for decision making.

In a dual board configuration, if both boards fail to reach the EPS,
the problem is probably the bus or the EPS itself, so the boards
should keep alternating rather than one locking the other out
permanently, in case the fault is transient.

In a dual board configuration, each board should have different delays
at startup before starting processing so they don't get into a
situation where they kill each other at the same time over and over.
