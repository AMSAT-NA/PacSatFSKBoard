This document describes design and debugging information for the
PACSAT AFSK board.

This document mostly describes internals to the board.  For information
on external connections, see the ICD document.

Copyright Corey Minyard, 2026
Licensed under CC BY-SA 4.0

# Getting the Design Ready to Build

You deliver three basic components to the board manufacturer: A BOM
(Bill of Materials), a placement/position file (pos), and gerbers.

To generate the files for a build, do the following from the main
PacSatFSKBoard directory:

Remove the old files:
```
  rm -r gerbers PacSat_AFSK-all-pos.csv
```

The BOM is generated directly from the PCB file, so there is no BOM
export from KiCad.  Make sure the PCB is up to date with the
schematic and saved.

On the PCB Editor window in KiCad, click on "File", then "Fabrication
Outputs", then "Component Placement" and use the defaults, except
*IMPORTANT* make sure the "Exclude all footprints with the Do Not
Populate flag set" box is *not* checked (the picture at the end of
this file shows it checked; that was the old procedure) and set the
format to "CSV".  FixupPOS.py removes the parts that are not fitted
for the board configuration, and it needs all of them in the file to
do that.  It will complain if fitted parts are missing.  It will be
saved under the name `PacSat_AFSK-all-pos.csv`.  This is placement for
both sides of the board.  Then close this window.

Under the same menu now choose "Gerbers" and use the defaults.  It
saves by default in the output directory "gerbers".  Click on
"Generate Drill Files" and generate those.  Close that window then click
on "Plot" then close the window.

A section at the end of this file has pictures of the various windows
used for generating the outputs.

Now you must generate the BOM and process the position file.  Both
programs take the same board configuration options, which select the
parts to fit; see the Board Configurations section of the ICD, or run
`./BoardConfig.py -help`.  You must give the same options to both.  To
see what a configuration changes relative to the schematic, run
`./BoardConfig.py <options> -list`.

I'm going to put the output files in a PacSat directory in my home
directory.  For example, for board 1 of a dual-board pair sharing
antennas through a diplexer, do the following:
```
  OPTS="-board 1 -shared -antenna diplexer"
  ./FixupBOM.py $OPTS PacSat_AFSK.kicad_pcb ~/PacSat/PacSat_AFSK-bom.csv
  ./FixupPOS.py $OPTS PacSat_AFSK-all-pos.csv ~/PacSat/PacSat_AFSK-pos.csv
  zip -r ~/PacSat/PacSat_AFSK-gerbers.zip gerbers/
```

Without any configuration options, the schematic's DNP settings are
used as-is.  This is the equivalent of running:
```
  OPTS="-board 0 -fit R228 -power-off"
```

which is board 0 with the external power off line to PC104 in place.
Both programs can write .csv, .xls, or .xlsx files, or CSV to standard
output if the output file name is `-`.

If building for flight, add the `-space` option to FixupBOM.py so it
chooses low outgassing devices and a few space rated parts for
critical places, and add `-no-leds` to the configuration options for
both programs to remove the LEDs.  The RF splitter U52 must be
special-ordered with lower-outgassing epoxy, inform the board shop
about this.

Send those three files (PacSat\_AFSK-bom.csv, PacSat\_AFSK-pos.csv, and
PacSat\_AFSK-gerbers.zip) to your board manufacturer.

Take a picture of the "Board Physical Stackup" under the Board Setup
screen and send that with these files so the board stack is
documented.  Note that the Er for the board needs to be 4.5 for the
core and prepreg.  If it's different some things have to change.

Most of the parts on the board use tin.  A conformal coating will
help, but we may want to re-tin parts.

For flight boards, all LEDs and their resistors should be DNP.

## Notes for the board build

* Use Tg ≥ 170°C and ENIG surface finish.

* Er for the board needs to be 4.5 for the core and prepreg.

* Apply solder normally to the pad under U3 (the clock chip) even
  though it doesn't have a pad on the chip itself.  The solder
  will melt against the chip and supply a thermal path to the board.

* Same as above for U2 (the CPU chip).

* U3 (the clock buffer) is the automotive LMK1C1106-Q1.  If it is not
  available, use the commercial grade LMK1C1106PWR instead.  It has
  the same function, pinout, and 14-pin TSSOP (PW) package, but is
  rated for -40 to 105°C instead of -40 to 125°C.

* A flight build must special-order U52 (the RF splitter) with
  low-outgassing epoxy.  Contact Mini-Circuits about this.
  
* Hole sizes are finished plated hole sizes, ±0.075 mm.

* Board should be IPC-6012 Class 3.

* Vias should be filled and capped to IPC-4761 Type VII.

* The shields (S1-S9) are DNP by default and are added after testing,
  if required.  If the board will be conformal coated, do not have the
  board shop install them even if `-shields` is used; see the
  conformal coat notes below.

## Things to do after the board is tested:

* Add shields, if necessary (see the Shields section under Other
  Build Considerations).  If the board will be conformal coated, wait
  and install them as part of the coating step instead.

* Add the heat sink.  The heat sink will need to be added during
  testing, but make sure it is properly installed.

## Things to do after final programming, for flight

After the final programming of the TMS570, some things need to be done
to prepare for flight:

* Remove R8 on the nTRST line to avoid going into debug in flight.
  See
  https://e2e.ti.com/support/microcontrollers/arm-based-microcontrollers-group/arm-based-microcontrollers/f/arm-based-microcontrollers-forum/1699851/tms570ls0914-how-to-pull-ntrst/6546042
  for details on why.

* Remove R158.  This prevents a failure in the USB chip from disabling
  the watchdog timer.

* Make sure R161 is removed.  It is DNP by default but may have been
  installed during testing.

* Remove Q19.  This prevents a failure in Q19 or the USB chip from
  holding the TMS570 in reset.  This is critical because a thick oxide
  MOSFET is more susceptible to radiation damage and it generally
  fails shorted.  You could replace it with a different part less
  susceptible to failure, but that part still might fail or the USB
  device might fail, so it's better to remove it.

* If not using the USB for an umbilical, remove Q9.  Same MOSFET as
  Q19 above.  Failure of Q9 is not critical, but it is also not
  required on the board in this case.  If using USB for umbilical, you
  need Q9 to report umbilical attached to the satellite.

* Complete flux removal and ionic cleanliness tested.

* Large inductors and the heat sink staked.

* After staking, a space-rated conformal coat may optionally be
  added to the board.  This will help with tin whiskers and debris.
  Mask:

  * All the connectors: PC104, MMCX, U.FL, J7, J10, J11, and the JTAG
    headers
  * The mounting holes
  * L30, C125, L33, C127, L35 and C112.  These are small capacitors
    and inductors in parallel with those that are most affected by
    the increased capacitance caused by the coat.  If these cannot be
    masked then the capacitors will need to have their values reduced
    by 0.1pF.

  If using shields, that complicates things with a conformal coat.
  The conformal coat needs to go on the areas under the shields, so
  the shields cannot be installed before coating.  Mask the shield
  solder pads when coating the board.  Coat the shields inside and
  out separately, masking the castellations and about 1 mm up the
  walls.  Then solder the shields down, remove the flux locally, and
  touch up the coating over the solder joints and the bare strip at
  the base of the shields, using the same coating material.

After doing all this you will not be able to program the board using
JTAG, and the watchdog cannot be disabled.

# Other Build Considerations

* Some power supplies have a partial PC104 that one board will plug in
  to.  If you have one of those, you may not want all the extra pins
  hanging in space.  In this case, for each of J1 and J2, instead of
  ordering an ESQ-126-39-G-D for J1 and J2, you would order a set of
  smaller connectors, an ESQ-1xx-39-G-D for the places that have power
  supply pins, and an ESQ-1xx-37-G-D for the places without pins,
  where xx is the number of pins per row on the connector.  For
  instance, if the power supply only had pins 21-32 and pins 39-52,
  you would order: ESQ-110-37-G-D (pins 1-20), ESQ-106-39-G-D (pins
  21-32), ESQ-103-37-G-D (pins 33-38) and ESQ-107-39-G-D (pins 39-52).

* For flight boards, U5, U34, and U24 (if populated) have the option
  for a space-rated part that's chosen if you build the BOM for
  flight.  These are critical parts where the only latch up protection
  is in the external power supply.  If you are paranoid, pick the
  space-rated part.

## Shields

The board has places to install shields over almost all RF components.
Desense testing has shown that the board does not really need the
shields for protection from local noise.  However, noise from other
boards may be an issue.  This is not likely, but the shields can be
installed in that case.

The shields are off-the-shelf components, TE Connectivity 2118706-4
one piece aluminum shields.  They will have some effect on inductors
near the shield due to the nickel flash under the tin plating, but
it should be minimal.

A two piece shield with a frame and cover is available with the same
layout, 2118714-2 for the frame and 2118713-4 for the cover, but they
are steel, and a shield with a cover has a risk of the cover coming
off.

# Setting up the USB chip

The first thing you must do is program the USB chip.  This is done
with the Infineon USB Configuration Utility and must be done on a
Windows machine, unfortunately.

Start the utility, plug the board in to a USB port, choose "Select
Target" then select the device (it should be the only one) and click
on "Connect".

Click on SCB 0.  It should be in UART mode.  Click on "Configure" and
set to 2-pin mode, 38400N81.  Click on "Notification LED" and set
everything to "None".  Then go to SCB 1 and do the same, except set it
to 9600N81.

Click on CapSense/BCD/GPIO and click on "Configure" by "Unused GPIO's
drive mode".  GPIOs 2, 3, and 9 should all be set to "Drive 0".  GPIO
17 should be set to "Drive 1" (this is the umbilical attached
line). The rest should be tristate.

The GPIO pins on the USB device can be controlled with the cygpio
command in the hostutils/linux directory in the PacSatSw repository.

# Hooking Up JTAG and a serial port

The board uses a standard 10-pin 2x5 1.27mm pitch JTAG connector for a
debugger hookup.  The standard TI XDS110 debugger should work, though
I have not tried it.  I am using an LP-XDS110 from TI
(https://www.ti.com/tool/LP-XDS110).  You will need to get a cable,
since that doesn't come with the debugger board.  You can get one
at https://www.adafruit.com/product/1675
or https://www.digikey.com/en/products/detail/olimex-ltd/ARM-JTAG-20-10/3471401

Besides being a lot cheaper than the standard XDS110, the LP-XDS110
also has a serial port built in, so you don't have to have a separate
serial port interface if you need that.

On version 2 boards, jumper J12 is the serial interface (3.3V) and the
TX and RX lines are labeled under the pins.  The unlabeled pin is
ground.

On version 3 boards, there are two CPUs and two serial ports.  The
serial port for the main CPU is on PC104 J2, TX is pin 2 and RX is
pin 1.  The serial port for the antenna controller is on J1, TX is pin
2 and RX is pin 1.

On version 4 boards, the main CPU's serial port is wired to J2 pin 21
(TX) and 22 (RX).  This is for an external umbilical going through the
power supply to control the board once the satellite is assembled.

Remember, hook TX on one board to RX on the other.  Don't hook TX to
TX.

For version 3 and later boards, the serial ports are available via a
USB to serial converter.  The first serial port is the main CPU and
the second is the antenna controller.  Do not hook up the serial port
lines on the PC104 if USB is connected, they are the same lines.

The reset button on the LP-XDS110 resets the board.

The jumper on the LP-XDS110 decides which device powers the level
shifters.  If you are just using the serial port, the jumper should be
set to "XDS".  Otherwise the level shifters won't get power and they
won't work very well (you get erratic behavior).  If you have the JTAG
connector hooked up, the jumper should be set to "EXT" (or "TGT").
Otherwise the LP-XDS110 will be providing power to the device, which
you don't want.  In that case the PacSat board is powering the level
shifters.

On Linux the serial devices will appear as /dev/ttyACM\<x\> for the main
CPU and /dev/ttyACM\<x+1\> for the second CPU.

# Initial Board Programming

The first thing you must do is program the main software onto the main
CPU (TMS570) with Code Composer Studio 12.8.1 through the debug port.
You need an XDS110 device of some kind, see the previous section for
details on that and hooking up a serial port.  You can find more
details on this in the PacSatSw repository.

It's recommended to power with USB while doing this.  Using the cygpio
utility, disable the watchdog and enable power with:

```
$ sudo cygpio 1 nowdog 1
$ sudo cygpio 1 power 1
```

Note: Don't enable power here if you have external power applied
through the PC104.  When programming with the XDS110 at any time, you
need to disable the watchdog timer.  You don't want it resetting the
CPU while programming.

After that you can program the main CPU with JTAG.

On the main CPU serial port you should see it boot.  It will enable
the ACP by default, but that must be programmed, too, to work.

To program that, pull up Code Composer Studio 20.5.0 or later and load
the PacSatSPII2CSysconfig workspace.  This contains the internal
configuration for the device and must be programmed first before
anything else will work.  Failing here can brick the chip.  But it's
small and not likely to fail.

After that, program the PacSatSPII2C workspace to get the normal
software on the ACP.  You must cycle the power on the chip before you
can program it after programming the previous one to get it in the
right state.

After this, the board should be functional.

# Hooking Up Power

## Version 2

Version 2 boards build only takes 5V.  There is a build option (or
some solder work) to remove the 3.3V regulator and supply 3.3V through
an external interface.

To hook up 5V, you can use jumper J5 (which is right by the PC104).
The 5V pin is labeled on the board.  Or you can use PC104 connector J2
(H2) pin 25 or 26 for 5V.

For external 3.3V, remove U4, R119, and R120.  Then 3.3V comes in
jumper J6.  This could also be done from the PC104 J2 (H2) pin 27 or
28, but you would need to add resistor R111, which is not installed by
default, or one of the other 3.3V entry points on the PC104, also not
installed by default.

You obviously must hook up ground.  On the PC104 this is J2 (H2) pins
29, 30, and 32.  The other power pins have an associated ground.

There are also other pins on the PC104 which can supply 5V and 3.3V,
matching some power supplies, but certain resistors need to be
installed to do this.  They are not installed by default.

## Version 3 and later

Version 3 and later boards must be supplied with both 5V and 3.3V.
There are unpopulated headers on the board that you can install to
supply power (removed version 4 and later), but it's recommended to
go through the PC104 or USB to supply power.

For development, USB is the simplest, so unless you need to measure
power usage, just use USB.

For flight or flight testing, you will use the PC104 pins.  The PC104
pins are the same ones as used for the Version 2 board, PC104
connector J2 (H2) pin 25 or 26 for 5V and PC104 J2 (H2) pin 27 or
28.

If you need to power from some other voltage, there is space to add a
buck regulator like a TPS61379-Q1 by the PC104 connector.  Or a
buck-boost or other options.  Currently this design assumes that
incoming power is stable +5V and +3.3V.

See the USB section for details on powering from that.

# USB

(Version 3 and later boards only.)

There is a type C USB connector on the board.  It has three functions:
accessing the serial port on the processor, powering the board for
development, and controlling some GPIO lines and reset.

The USB chip, a CY7C65215, should be configured first before using the
board.  See "Setting Up the USB Chip" for details.

## USB Serial Ports

The serial ports to the main processor and the antenna control
processor are available through a USB to serial converter.  The first
is the main CPU and the second is the ACP.  They are standard USB
serial devices, so no special drivers should be needed.

On version 3 boards, if USB is plugged in, do not connect to the
serial lines on the PC104.  The same lines go to the USB to serial
converter and are driven by that chip.

## USB Power

The USB circuitry is powered by the USB interface.  If a USB cable is
not plugged in, it will not be powered, the USB power interface is
designed to block power from flowing from the main power rails to the
USB circuits.

If USB is plugged in, can provide power to the board through the USB
interface.  This is controlled by GPIO9 on the USB chip, see the main
USB section above for details.  It is off by default.

You can power the board separately and use the USB section at the same
time as long as you don't enable GPIO9 on the USB chip.

The 5V will experience some power drop due to the ideal diodes used to
switch power on.  At 1A it will sag about 0.24V.  The 3.3V power is
boosted a bit in the USB power converter and will range from 3.2V to
3.4V.

On version 4 and later boards, the chip used to switch power to the
main power bus has a current monitor on it.  This is connected to two
of the extra ADCs in the ACP section, so you can measure the current
there.  See the chip documents for details.

# RF Connections

See the ICD document.

# RF Loopback Testing

The Transmit AX5043 has an 18nH inductor installed for its PLL.  This
doesn't seem to affect ranging at 435MHz, but it allows it to range in
the 145MHz area, too.

You can use this to do a loopback test, transmit out in the 145MHz
area and receive there, too.  The receiver will pick up stray output
from the transmitter on the board, but the power will be very low.
(This was tested without shields, shields might eliminate that.)  When
going out the antenna port to a nearby antenna and then back in, the
power will be much stronger, though still not very strong.

This should work through the diplexer, if that is installed, but you
can't test the actual antennas in that case.

With this, it is possible to test the entire RF chain.

# Hardware Watchdog

The USB interface GPIO_3 can be set to 1 to disable the watchdog
timer.  When programming and debugging you need to disable the
watchdog.

R161 can also be installed to disable the watchdog timer.

# I2C

I2C can be run to the PC104.  These are on J1 (H1) pins 41 and 43,
which is semi-standard.

On version 3 and later boards, U32 and U38 must be installed (the
default) and then the PC104\_I2C\_EN\_N line must be enabled to turn
on access to this.  To permanently add a connection, U32 and U38 can
be removed and a 0402 zero-ohm resistor connected between pins 2 and 4
on both devices.

On version 2 boards, resistors R113 and R122 need to be installed.

The TMS570 processor provides pull ups for the I2C lines, so external
ones are not necessary.  There are places to install external pull up
if necessary.

# CAN Bus

Two CAN buses are routed to the PC104 and they are on by default.  CAN
A is on H1 (J1) pins 3 (the +) and 1 (the -).  CAN B is on H2 (J1)
pins 51 (the +) and 52 (the -).

CAN A is routed to CAN3 on the CPU, and CAN B is routed to CAN2 on the
CPU.  That is a bit confusing.

The AMSAT LIHU uses pins H2 51 and 52, so that's why that choice was
made.  A number of other board use H1 pins 1 and 3, so that matches those
boards.

CAN A can be disabled by removing U14 and R50 and R51.  CAN B can be
disabled by removing U22 and R89 and R90.

# PC104 Serial Ports

The second serial port from the processor is run to PC104 J2 (H2) pins
24 (RX) and 23 (TX).  On version 3 and earlier boards this was H2-22
and H2-21, but that was a mistake.

On version 3 and later boards, U39 and U40 must be installed (the
default) and then the PC104\_SER\_EN\_N line must be enabled to turn
on access to this.  To permanently add a connection, U39 and U40 can
be removed and a 0402 zero-ohm resistor connected between pins 2 and 4
on both devices.  Note that you can also use these pins as GPIOs if you
don't need a serial port.

On version 2 boards, You need to install R123 and R124 to make this
connection.  However, RX and TX are backwards so special jumpering on
R123 and R124 will be required to make it work.

On version 4 and later boards the main serial port is wired to PC104
J2 (H2) pins 22 (RX) and 21 (TX) by default.  This can be moved to
pins 20 and 19 by removing R206 and R207 and adding R208 and R209 (for
board 2).  This connection is primarily for where the power supply
passes a serial connection from the umbilical cord.

# Outgassing considerations

Per my understanding of outgassing, you don't have to worry about
normal black plastic chips, black plastic transistors, black plastic
diodes, ceramic capacitors, or resistors.

The BOM fixup program, which adds the actual device numbers, has a
`-space` option that switches to low outgassing inductors and
ferrites.

This leaves connectors and a number of special devices:

* Crystals - O 16,0-JT22CT-A-P-3,3-LF, ABS07AIG-32.768KHZ-6-1-T - ?

* PC104 connector - This is the part number specified by Pumpkin
  Space.
  
* 10-pin antenna control and ADC connectors - These are Harwin Gecko
  G125 series, rated low outgassing and high reliability.
  
* JTAG connectors - FTSH-105-01-L-DV-K - Not sure about these, but they
  can be removed before flight.
  
* MMCX Connectors - Samtec MMCX-J-P-H-RA-TH1 - These are PTFE
  9002-84-0 (teflon).

* LEDs - Remove or do not populate on flight boards.

* RF splitter - SCPS-4-62+ - Per MiniCircuits, these need to be
  ordered with special epoxy for space.
  
* The board itself - Need to make sure it's properly built with the
  right materials.


# Differences between the Version 2 and Version 3 board

* The ACTIVE\_N GPIO is now ACTIVE, changed to positive logic.

* The OTHER\_FAULT\_N GPIO is now OTHER\_FAULT, changed to positive
  logic.

* The OTHER\_HW\_POWER\_OFF\_N GPIO is changed to
  OTHER\_HW\_POWER\_ST.  It is now positive logic, and the name has
  been changed to reflect that it is measuring the other power off
  state.

* OTHER\_ACTIVE\_N has changed to positive logic, OTHER\_ACTIVE now.

* A DAC has been added to the AX5043 SPI bus to control the quiescent
  current into the PA.  This should allow the power usage of the PA to
  be directly controlled.  There is also an uninstalled resistor that
  can be installed (and the DAC removed) as a build option.

* The serial RX and TX lines on the PC104 were backwards on the
  version 2 board.  They are fixed on the version 3 board.

* Unfortunately, CAN A was moved on the PC104 from pins 23 (+) and 24
  (-) to pins 5 (+) and 6 (-).  Pins 23 and 24 are already used on the
  power supply for ground and alternate I2C, so they could not be used
  for CAN.

* Switches were added for connecting the I2C and serial lines to the
  PC104.  They are controlled by PC104\_I2C\_EN\_N and
  PC104\_SER\_EN\_N.
  
* There is a thermsistor added by the oscillator for frequency tuning,
  and for general temperature measurement.  This goes into AD1IN[09].

* The RTC has been redesigned so it works better when not powered.
  The version 2 RTC had a diode with too much leakage and insufficient
  capacitance.  The main power to the RTC also dropped too fast for it
  to take over from battery power.  The main power has a diode and
  capacitance added to slow the voltage drop there, and the diode has
  been replaced with a low leakage one and the capacitance has been
  increased.  In Version 2 the software sets up the RTC to be powered
  only by battery to avoid the main power drop issue, this will no
  longer be required on Version 3.
  
* PA\_PWR\_EN is now positive logic to account for the external PA
  power control changes.

* SPI 5 from the processor is run to an antenna controller
  and switches were added to allow ANT\_EN\_N to turn on the
  antenna controller
  
* Pin 9, GIOA[2] was changed from OTHER\_PRESENCE\_N to ANT\_IRQ\_N.
  OTHER\_PRESENCE\_N didn't need to be on a line with an interrupt,
  and ANT\_IRQ\_N obviously does.  OTHER\_PRESENCE\_N is moved to
  pin 86, AD1EVT.
  
* PC104\_GPIO4 and ACTIVE are switched.  PC104\_GPIO4 is now pin 133
  (GIOB[1]) and ACTIVE is now N2HET1\_18.  ACTIVE would not need to be
  used as an interrupt as it is output only, but PC104\_GPIO4 could,
  and if we need another interrupt input into the main CPU from
  something else PC104\_GPIO4 could be used for that.

* The CANB connections to the PC104 connector were not on the partial
  PC104 connector.  Move them to be on that connector in case this
  interfaces to a board with a partial PC104.  This moves them from
  H1-33 and H1-34 to H1-29 and H1-30.
  
* The ABF0 line from the power supply is run to PC104\_ABF0 on the
  CPU.  This goes through a MOSFET to avoid latch up and to isolate,
  so the logic is inverted from the PC104.
  
* PC104\_TX2 and PC104\_RX2 are now run to different pins, moved from
  H2-21 and H2-22 to H2-23 and H2-24.  The main CPU serial port is run
  to H2-21 and H2-22.

# Differences between the Version 3 and Version 4 board

Version 4 boards do not have the serial ports run to the PC104
connector as they were before.  Instead, the main serial port from the
TMS570 goes to pins to the power supply that are designed to pass
through to an umbilical.

SPI1 and SPI5 were switched.  SPI1 was for the AX5043s, but that uses
lower drive outputs (2ma).  SPI5 has 8ma outputs and is more suitable
for driving the AX5043 bus with more things on it.

The version 4 board has PC104\_I2C\_EN and PC104\_SER\_EN positive
logic, those were negative logic on the version 3 board.

The version 4 board no longer has a watchdog disable jumper.  That
is accomplished from the USB chip now.

The version 4 board no longer has plugs for +5V and +3.3V.  Use the
PC104 or USB for power.

The version 4 board no longer has U4, the 3.3V power converter.

The version 4 board has UMBILICAL\_ATTACHED where OTHER\_HW\_POWER\_ST
was.  This lets you know if the USB chip is powered.

The version 4 board has a different DAC driving the PA bias.  The
previous one had issues.

The PC104\_ABF now runs through an analog switch for latch up
protection, and is now named PC104\_ABF\_N because it's now negative
logic since there is no MOSFET supplying the latch up protection.

The version 4 board changes all the AX5043 power controls to positive
logic.

The version 4 board changes the ANT\_EN line to positive logic.

The version 4 board no longer has direct power control of the ACP
ADCs, they are powered with ANT\_+3.3V now.  The line that did that
out of the ADC (PA25) is now the enable for PC104 GPIOs 7 and 8 and
for connecting the ADC I2C line to the PC104.

GPIOs have been reworked to have switches to enable or disable them on
the PC104 bus.  Now only GPIOs 1, 4, 7, and 8 are on the bus.  GPIO2
was changed into an enable line for GPIOs 1 and 4.

The CAN bus connections, many GPIOs, and the dual board control lines
are moved on the PC104 connector to match with or avoid conflicts with
the LIHU lines.

The +5V bus was renamed +5Vext for external power and a current
regulated +5V bus was added.  This allows latch up situations in the
CAN bus, +3.3V regulator, and a few other places to be corrected.  The
PC104\_ADC4 line was converted to PWR\_FLAG\_5V for monitoring that
current regulator.

CAN\_A\_EN\_N and ANT\_SPI\_CS are swapped.

The TX DAC is powered from +5V so it's not a latch up issue on the SPI
bus.  It does need to be set to 0 when the PA is powered off.

The enable for the antenna control power, ANT\_POWER\_EN, was changed
from negative to positive logic for switching from a MOSFET to a power
supervisor.

The measurement and fault output of the antenna control power
supervisor are run to ADC1IN[0] and ADC1IN[19] respectively.

The voltage reference for the TMS570 ADC is now at 3.0V.  This will
require some software changes for things using the ADC.

The FEED\_WATCHDOG and ABF0\_N lines are switched.  ABF0\_N needs a
pull up by default.

Switch AX5043\_SEL\_TX\_N, AX5043\_SEL1\_N, and AX5043\_SEL4\_N with
AX5043\_EN\_RX1, AX5043\_EN\_RX2 and AX5043\_EN\_RX3.  It's important
for the selects to be pull down at reset to avoid power flowing back
into the AX5043s.  It's not important with the enable lines, as the
power is off to those devices, anyway, at startup.

Switch AX5043\_EN\_TX and UMBILICAL\_ATTACHED\_N.  It is important
that UMBILICAL\_ATTACHED\_N be a pull up at reset to avoid causing
issued on the shared umbilical line.  The AX5043\_EN\_TX doesn't
matter, as all AX5043 power is off at startup.

Current measurements (ILM lines) are run from the 3.3V and SPPA\_VCC
current limiters to TMS570 ADC inputs.  The antenna power current
limiter runs to an extra ADC input in the antenna control section.

The active/standby switches are replaced with a resistor array and
some working of FAULT and OTHER\_PRESENCE has changed.  Nothing
should be functionally different from a software point of view.

OTHER\_HW\_POWER\_OFF now is OTHER\_HW\_POWER\_OFF1\_N and has a
companion OTHER\_HW\_POWER\_OFF2\_N that must both be asserted to
power off the other board.  Both are now negative logic.  The new line
is shared with the yellow LED, so the function of the yellow LED line
changes.  The yellow LED becomes a "other board powered off"
indicator.

# IO Connections on the PacSat AFSK processor

These are the pins on the TMS570 processor, where they go, what they
do and some notes at the end with some more details.

The "G" column shows the GPIO usage and capability.  The first letter
is how the GPIO is used: I for input, O for output, B for
bidirectional, blank if not used as a GPIO, and ? if the function is
not known (the PC104 pins).  The second letter is U for pullup by
default and D for pulldown after reset, or blank if the pin cannot be
used as a GPIO.

|Pin	|CPU Pin Name			|Schematic Name			|G |Description |
|----	|------------			|--------------			|--|----------- |
|1		|GIOB[3]				|OTHER\_FAULT			|ID|Fault line from other board|
|2		|GIOA[0]				|PC104\_GPIO1			| D|PC104 pin H2-11|
|3		|MIBSPI3NCS[3]			|I2C\_SCL				|OU|RTC control (MAX31331TETB+) |
|4		|MIBSPI3NCS[2]			|I2C\_SDA				|BU|RTC control (MAX31331TETB+) |
|5		|GIOA[1]				|AX5043\_IRQ\_RX1		|ID|Interrupt from AX5043 RX1 |
|6		|N2HET1[11]				|AX5043\_EN\_TX			|OD|Power enable for AX5043 TX |
|7		|FLTP1					|						|  | |
|8		|FLTP2					|						|  | |
|9		|GIOA[2]				|ANT\_IRQ\_N			|ID|Interrupt from the antenna control chip |
|10		|VCCIO					|						|  | |
|11		|VSS					|						|  | |
|12		|CAN3RX					|CAN\_A\_RX				|IU|CAN bus transceiver |
|13		|CAN3TX					|CAN\_A\_TX				|OU|CAN bus transceiver |
|14		|GIOA[5]				|AX5043\_IRQ\_RX4		|ID|Interrupt from AX5043 RX4 |
|15		|N2HET1[22]				|FEED\_WATCHDOG(3)		|OD|Resets the hardware watchdog timer |
|16		|GIOA[6]				|OTHER\_ACTIVE			|ID|Active line from other board |
|17		|VCC					|						|  | |
|18		|OSCIN					|						|  | |
|19		|Kelvin\_GND			|						|  | |
|20		|OSCOUT					|						|  | |
|21		|VSS					|						|  | |
|22		|GIOA[7]				|AX5043\_IRQ\_RX3		|ID|Interrupt from AX5043 RX3 |
|23		|N2HET1[01]				|OTHER\_HW\_POWER\_OFF2\_N(2)	|OD|Yellow LED / 2nd other board power off |
|24		|N2HET1[03]				|AX5043\_EN\_RX4		|OD|Power enable for AX5043 RX 4 |
|25		|N2HET1[00]				|						|OD|Red LED |
|26		|VCCIO					|						|  | |
|27		|VSS					|						|  | |
|28		|VSS					|						|  | |
|29		|VCC					|						|  | |
|30		|N2HET1[02]				|						|OD|Green LED |
|31		|N2HET1[05]				|LNA\_ENABLE(1)			|OD|Used to enable the LNA |
|32		|MIBSPI5NCS[0]			|CAN\_A\_EN\_N(2)		|OU|CAN bus A transceiver enable |
|33		|N2HET1[07]				|AX5043\_SEL\_TX\_N(1)	|OD|SPI chip select for AX5043 TX |
|34		|TEST					|					    |  | |
|35		|N2HET1[09]				|AX5043\_SEL4\_N(1)		|OD|SPI chip select for AX5043 RX4 |
|36		|N2HET1[04]				|AX5043\_SEL1\_N(1)		|OD|SPI chip select for AX5043 RX1 |
||||||
|37		|MIBSPI3NCS[1]			|MRAM\_NCS3(2)			|OU| |
|38		|N2HET1[06]				|CPU\_RX				|ID|PC104 pin 92 |
|39		|N2HET1[13]				|CPU\_TX				|OD|PC104 pin 88 |
|40		|MIBSPI1NCS[2]			|MRAM\_NCS2(2)			|OU| |
|41		|N2HET1[15]				|ANT\_SPI\_CS			|OD|SPI select for the antenna controller |
|42		|VCCIO					|						|  | |
|43		|VSS					|						|  | |
|44		|VSS					|						|  | |
|45		|VCC					|						|  | |
|46		|nPORRST				|Power\_Reset\_N(6)		|  |Power on reset line. |
|47		|VSS					|						|  | |
|48		|VCC					|						|  | |
|49		|VCC					|						|  | |
|50		|VSS					|						|  | |
|51		|MIBSPI3SOMI			|MRAM\_MISO				|IU| |
|52		|MIBSPI3SIMO			|MRAM\_MOSI				|OU| |
|53		|MIBSPI3CLK				|MRAM\_CLK				|OU| |
|54		|MIBSPI3NENA			|MRAM\_NCS1(2)			|OU| |
|55		|MIBSPI3NCS[0]			|MRAM\_NCS0(2)			|OU| |
|56		|VSS					|						|  | |
|57		|VCC					|						|  | |
|58		|AD1IN[16] / AD2IN[0]	|						|  |Thermsistor near the processor |
|59		|AD1IN[17] / AD2IN[01]	|BOARD\_NUM				|  |Board Number |
|60		|AD1IN[00]				|SSPA\_VCC\_ILM(8)		|  |Power reading from the PA current limiter |
|61		|AD1IN[07]				|PWR\_FLAG\_AX5043(7)	|  |Power flag from the AX5043 current limiter |
|62		|AD1IN[18] / AD2IN[02]	|						|  | |
|63		|AD1IN[19] / AD2IN[03]	|ANT\_POW\_GOOD(9)		|  |Power good from the antenna power limiter (low while enabled = fault) |
|64		|AD1IN[20] / AD2IN[04]	|VER\_BIT0				|  |Board version number bit 0 |
|65		|AD1IN[21] / AD2IN[05]	|VER\_BIT1				|  |Board version number bit 1 |
|66		|ADREFHI				|						|  | |
|67		|ADREFLO				|						|  | |
|68		|VSSAD					|						|  | |
|69		|VCCAD					|						|  | |
|70		|AD1IN[09] / AD2IN[09]	|OSC\_TEMP(5)			|  |Thermsistor by the oscillator |
|71		|AD1IN[01]				|VBAT					|  |Voltage from the battery rail divided by 19 |
|72		|AD1IN[10] / AD2IN[10]	|						|  | |
||||||
|73		|AD1IN[02]				|REV\_PWR(4)			|  |Reverse RF TX Power |
|74		|AD1IN[03]				|FWD\_PWR(4)			|  |Forward RF TX Power |
|75		|AD1IN[11] / AD2IN[11]	|PWR\_FLAG\_LNA(7)		|  |Power flag from the LNA current limiter |
|76		|AD1IN[04]				|SSPA\_POW\_GOOD(9)		|  |Power good from the PA current limiter (low while enabled = fault) |
|77		|AD1IN[12] / AD2IN[12]	|						|  |+5V power measure, linear from 0-2.5V |
|78		|AD1IN[05]				|PWR\_FLAG\_5V(7)		|  |Power flag from the +5V current limiter |
|79		|AD1IN[13] / AD2IN[13]	|						|  |+1.2V power measure, 0-1.2V |
|80		|AD1IN[06]				|						|  |+3.3V power measure, 0-1.65V |
|81		|AD1IN[22] / AD2IN[06]	|3.3V\_ILM(8)			|  |Power reading from the 3.3V current limiter |
|82		|AD1IN[14] / AD2IN[14]	|VER\_BIT2				|  |Board version number bit 2 |
|83		|AD1IN[08] / AD2IN[08]	|POWER\_TEMP(5)			|  |Thermsistor in power conversion section |
|84		|AD1IN[23] / AD2IN[07]	|PA\_TEMP(5)			|  |Thermsistor near the PA |
|85		|AD1IN[15] / AD2IN[15]	|VER\_BIT3				|  |Board version number bit 3 |
|86		|AD1EVT					|OTHER\_PRESENCE\_N		|ID|Presence line from other board |
|87		|VCC					|						|  | |
|88		|VSS					|						|  | |
|89		|CAN1TX					|UMBILICAL\_ATTACHED\_N(2)	|IU|An umbilical is attached somewhere.|
|90		|CAN1RX					|AX5043\_EN\_RX1		|OU|Power enable for AX5043 RX 1 |
|91		|N2HET1[24]				|AX5043\_SEL2\_N(1)		|OD|SPI chip select for AX5043 RX2 |
|92		|N2HET1[26]				|AX5043\_SEL3\_N(1)		|OD|SPI chip select for AX5043 RX3 |
|93		|MIBSPI1SIMO			|ANT\_SPI\_SIMO			| U|SPI MOSI for the antenna controller |
|94		|MIBSPI1SOMI			|ANT\_SPI\_SOMI			| U|SPI SIMO for the antenna controller |
|95		|MIBSPI1CLK				|ANT\_SPI\_CLK			| U|SPI clock for the antenna controller |
|96		|MIBSPI1NENA			|AX5043\_EN\_RX2		|OU|Power enable for AX5043 RX 2 |
|97		|MIBSPI5NENA			|AX5043\_EN\_RX3		|OU|Power enable for AX5043 RX 3 |
|98		|MIBSPI5SOMI[0]			|AX5043\_MISO			| U|SPI MISO for the AX5043s |
|99		|MIBSPI5SIMO[0]			|AX5043\_MOSI			| U|SPI MOSI for the AX5043s |
|100	|MIBSPI5CLK				|ANT\_SPI\_CLK			| U|SPI clock for the AX5043s |
|101	|VCC					|						|  | |
|102	|VSS					|						|  | |
|103	|VSS					|						|  | |
|104	|VCCIO					|						|  | |
|105	|MIBSPI1NCS[0]			|CAN\_B\_EN\_N(2)		|OU|CAN bus B transceiver enable |
|106	|N2HET1[08]				|ANT\_EN(1)				|OD|Power control for the antenna chip|
|107	|N2HET1[28]				|PA\_DAC\_SEL\_N(1)		|OD|Select pin for the PA DAC Iref, on the AC5043 SPI bus |
|108	|TMS					|JTAG pin				|  | |
||||||
|109	|TRST					|JTAG pin				|  | |
|110	|TDI					|JTAG pin				|  | |
|111	|TDO					|JTAG pin				|  | |
|112	|TCK					|JTAG pin				|  | |
|113	|TCK					|JTAG pin				|  | |
|114	|VCC					|						|  | |
|115	|VSS					|						|  | |
|116	|nRST					|Processor\_Reset(6)	|  |Main reset pin for the processor |
|117	|nERROR					|FAULT\_N				|  |Output ERROR line from the processor|
|118	|N2HET1[10]				|OTHER\_HW\_POWER\_OFF1\_N(2)|OD|Power off the other board |
|119	|ECLK					|PC104\_GPIO14_EN(1)	|ID|PC104 pin H2-18 |
|120	|VCCIO					|						|  | |
|121	|VSS					|						|  | |
|122	|VSS					|						|  | |
|123	|VCC					|						|  | |
|124	|H2HET1[12]				|POW\_MEAS\_EN(1)(4)	|OD|TX power measurement enable |
|125	|H2HET1[14]				|PA\_PWR\_ON(1)			|OD|Enable PA power |
|126	|GIOB[0]				|AX5043\_IRQ\_RX2		|ID|Interrupt from AX5043 RX2 |
|127	|N2HET1[30]				|PC104\_SER\_EN(1)		|OD|Connect the 2nd serial port to the PC104|
|128	|CAN2TX					|CAN\_B\_TX				|OU|CAN bus B transmit |
|129	|CAN2RX					|CAN\_B\_RX				|IU|CAN bus B receive |
|130	|MIBSPI1NCS[1]			|ABF0\_N(2)				|IU|PC104 Pin H2-50 |
|131	|LINRX					|PC104\_RX				|IU|PC104 Pin H2-23 |
|132	|LINTX					|PC104\_TX				|OU|PC104 Pin H2-24 |
|133	|GIOB[1]				|PC104\_GPIO4			|OD| |
|134	|VCCP					|						|  | |
|135	|VSS					|						|  | |
|136	|VCCIO					|						|  | |
|137	|VCC					|						|  | |
|138	|VSS					|						|  | |
|139	|N2HET1[16]				|PC104\_I2C\_EN(1)		|OD|Connect the I2C bus to the PC104|
|140	|N2HET1[18]				|ACTIVE(1)					| D|PC104 Pin H1-27 |
|141	|N2HET1[20]				|AX5043\_PWR\_EN(1)		|OD|Main power enable for all AX5043s |
|142	|GIOB[2]				|AX5043\_IRQ\_TX		|ID|Interrupt from AX5043 TX |
|143	|VCC					|						|  | |
|144	|VSS					|						|  | |

(1) - These lines must be pulled down on reset.  They are:

      * Positive logic enables on things that must
	    be turned off when reset

	  * AX5043 select lines, which can feed back power when
	    turned off and cause odd behavior.

	  * The ACTIVE line, which must not glitch up on a reset.

(2) - These lines must be pulled up on reset.  They are:

      * Negative logic enables on things that must
	    be turned off when reset

	  * The OTHER\_HW\_POWER\_OFF1\_N and OTHER\_HW\_POWER\_OFF2\_N
	    lines, which must be pulled down on a reset.  The
		OTHER\_HW_POWER\_OFFx\_N lines have 10k pullups on them
		so they are ok even though they are on a pull-down at reset
		outputs from the TMS570.  These lines may glitch on
		power up and power down, so a glitch filter is required on
		the other end.

	  * The ABF and umbilical lines which are negative logic.
	    A pull up is required to avoid glitching this line
		on a reset and affecting other systems using the line.

	  * MRAM chip selects, which must be pulled up at reset.

(3) FEED\_WATCHDOG must be toggled at least once a second.  If it
isn't, the hardware watchdog will power off the board for 200ms and
power it back on.

(4) - A directional coupler and power measurement chips (ADL5501AK)
feed into the ADCs (Forward power to pin 74 AD1IN[3] and reverse to
pin 73 AS1IN[2]) and an enable for those parts into pin 124
N2HET1[12].  Pin 124 is pulled down by default, so the chips will be
disabled at reset.  The direction coupler is 4mm long with 0.1524mm
traces 0.127mm apart.  At full power out (+33dBm) this will result in
about -7dBm of power from the coupler.  The voltage for that can be
calculated from the chip manual.  See the section on Directional
Coupler for more details.

If you populate R134, remove R141, and change R199 to 50 ohms, this
will (perhaps) provide a more accurate sampling of the reverse RF
power and take the forward power from a tap on that line.  The value
of R134 would need to be calculated.  It is unknown how much of a
difference this will make, but the option is available.

(5) Thermsistors are connected to ADC pins on the processor to measure
temperatures on the board.  Resistance varies from 534 ohms (125C) to
188.5K (-40C).  There is a 10K bias, so this gives this gives a 0.17V
(125C) to 3.13V (-40C) voltage range.  It is supposed to be fairly
linear, but does require compensation by software.

(6) Power converters and current limiters that feed the CPU have their
power good outputs wire-or-ed to the processor power on reset pin.
When any of them senses there is a power issue, they will pull that
reset pin, so reset should happen automatically on any power up or
power problem.  As well, a power monitor sits on this line and holds
it low for 10ms after the 3.3V power is good.  The main processor
reset is only driven by the USB chip for access during development.

(7) These power flags are the active low fault/flag outputs from
various power converters.  These are binary outputs but read through
the ADC due to lack of GPIOs.

(8) The 3.3V, SPPA\_VCC, and external antenna power limiters have
an ILM output which lets you measure current draw through them.
The 3.3V and SPPA ones are on the main processor, the external
antenna power is on the extra ADC.

(9) These power flags are the active high fault/flag outputs from
various power converters.  These are binary outputs but read through
the ADC due to lack of GPIOs.

## Interrupts and GPIOs

On the TMS570, most normal pins can also be used at GPIOs, but they
are not capable of generating interrupts.  Only the GIOx[n] pins can
generate interrupts, and they are all used for that purpose.


## Notes on TMS570 ADC pins

The reference for the ADC is 3.0V.  This means values above 3.0V just
read as full value.  It's complicated to make this work correctly with
a voltage at 3.3V because the +3.3V power rail may be lower than 3.3V
(maybe 3.15V or so) and you can't have the reference above the power
rail per the TI specs.

# SPI bus issues

It appears the select lines on the AX5043 SPI have has a latch up issue.
I was seeing an occasional issue where the SPI bus would not work on a
reset, but once you went through and talked to all the AX5043s it would
start working again.

What appeared to be happening was one of the select lines to the devices
was going into latch up through the pullups in the CPU, and it was
messing up the bus.  When you pulled the select line for that device low
to communicate with it the latch up would go away.

This is worked around in software.  I'm not sure how to fix it in the
hardware, but a software workaround is easy.

This doesn't appear to be happening on the MRAM SPI bus.

# Other IO Connections

## Antenna Control Processor (ACP)

A small M0L1228QRGERQ1 microprocessor sits on SPI 5 from the main CPU.
It's main job is to provide SPI to I2C conversion, as the TMS570 CPU
only has one I2C bus and that goes to the RTC and the PC104 connector.
The I2C busses go to the external antenna control board.  See the ICD
for pinout information.

No suitable SPI to I2C converters could be found, and even the ones
that could be found were single I2C units and would have been bigger
and cost more than this small processor.

The small processor has its own JTAG debug connector J9 near the
bottom of the board.  This processor must be independently programmed
and a protocol between the main CPU and this processor must be created
to control the processor.

The small processor may be power controlled with the ANT\_EN\_N line,
which will automatically power down the external antenna control
board, too.  As well, the external antenna control board has an
independent power controlled by the small processor on its pin 18.

On the small processor, I2C0 is connected to I2CA on the antenna
connector, and I2C2 is connected to I2CB on the antenna connector.

I2C1 runs to the I2C2 pins on the PC104, for another possible I2C.
This I2C also runs to an ADC hooked to the same connector type as the
antenna control.  This can be used for external thermsistor inputs or
really anything else where an ADC is needed.  A few extra ADCs are
available from one of the chips if they are needed.

Power to the external antenna control board comes from 3.3V_p.  Normal
power is very low, but it draws a lot of power when burning the
release cables, so a fairly large power line runs to it.  Make sure to
read the antenna documentation for the exact requirements.

|Pin	|CPU Pin Name	|Schematic Name		|Description |
|----	|------------	|--------------		|----------- |
|1		|PA0			|ACP\_RX			|UART to the USB chip
|2		|NRST			|ANT\_NRST			|Reset line for processor
|3		|VBAT/VDD		|NRST				|
|4		|VSS			|GND				|
|5		|PA2			|ANT\_SPI\_CS		|SPI chip select from main processor, BSL\_Invoke
|6		|PA3			|ANT\_IRQ\_N		|Interrupt to main processor
|7		|PA4			|ANT\_SPI\_SOMI		|SPI SOMI from main processor
|8		|PA9			|ANT\_SPI\_SIMO		|SPI SIMO from main processor
|9		|PA10			|I2CA\_SDA			|ANT pin 2
|10		|PA11			|ANT\_SPI\_CLK		|SPI clock from the main processor
|11		|PA15			|I2CB\_SCL			|ANT pin 8
|12		|PA16			|PC104\_GPIO8		|or ADC\_14, PC104 SPI POCI
|13		|PA17			|ADC\_SCL and PC104\_I2C\_SCL	|or PC104 SPI clock
|14		|PA18			|ADC\_SDA and PC104\_I2C\_SDA	|or PC104 SPI PICO
|15		|PA19			|ANT\_JTAG\_SWDIO	|
|16		|PA20			|ANT\_JTAG\_SWCLK	|
|17		|PA21			|ANT\_POWER\_EN		|Enable power to external antenna controller
|18		|PA22			|I2CA\_SCL			|ANT pin 7
|19		|PA23			|					|Optional line to ANT pin 10
|20		|PA24			|I2CB\_SDA			|ANT pin 4
|21		|PA25			|PC104\_GPIO6		|PC104 GPIO 6
|22		|PA26			|PC104\_GPIO7		|ADC\_1, PC104 SPI select
|23		|VCORE			|					|
|24		|PA1			|ACP\_TX			|UART to the USB chip

Note that all lines running to the PC104 go through zero-ohm resistors
The GPIO/UART/BSL ones are populated, the others are not populated by
default.

BSL\_Invoke is now on the SPI pin, so it must normally be high when
the device is powered up, so the main processor must do this.  The BSL
protocol runs over the SPI connection, or can optionally run over the
serial port.

The PC104 GPIOs are arranged so that those lines can also be used as a
SPI bus, SPI1 on the processor.  These are labeled in the description
above with "PC104 SPI".  This requires disabling the extra ADC
chips.

### SPI Protocol

See https://github.com/cminyard/PacSatSPII2C for details on the
messaging on the SPI bus.

The I2C busses on the device are numbered by index in the messaging
protocol.  On this board, I2C index 0 in the message is I2CA out the
antenna control connector, and I2C index 1 is I2CB on the same.

I2C index 2 goes to the ADCs and optionally to the PC104 connector.
The ADCs are at addresses 0x48 and 0x49 on that bus.

The GPIOs are numbered as:

| GPIO Index | GPIO pin  | Description |
| ---------- | --------  | ----------- |
| 0          | 12 (PA16) | PC104\_GPIO8 | 
| 1          | 17 (PA21) | Enable +3.3V to the antenna control connector (ACC). |
| 2          | 19 (PA23) | Optional line to pin 10 on the ACC |
| 3          | 21 (PA25) | PC105\_GPIO6 |
| 4          | 22 (PA26) | PC104\_GPIO7 |

### Extra ADC

The Extra ADC section is designed for small range thermsistors, from
78 to 159 ohms.

The high side of the ADC input is a 4.7k resistor, with the above
thermsistor values you get ~.69ma of current, giving a voltage range
of 53.9mV to 108mV feeding in to the ADC.

1k resistors are in series from the measurement point to the ADC
inputs.  These have a negligible affect on the measurements, but
provide short circuit protection and filtering for the incoming
signals.

The ADC can be set for a 0.256V full scale range, so each bit is
.125mV.  The ADC is 12-bit and full range without noise issues.  So
with the above configuration, you get 384 useful values from the ADC.

If you have a different situation, the high side resistors and the
internal range settings in the ADC can be adjusted on a per-pin basis.
The ground connections on the other side run through zero ohm
resistors so that can be modified, too.

The ADC is powered with the antenna control sections power.

One of the ADC lines runs to the current monitor (ILM lines) current
limiters so current usage can be monitored.  U43 pin 6 (AIN2) comes
from the antenna power limiter U26.

## PC104 Pins

See the ICD for details.

# Traces, Vias, and Impedance

All RF lines are coplanar.

Lower current RF traces are 0.1725mm wide with either a 0.2032mm or a
0.5mm coplanar clearance, .109mm over ground.  The higher current path
right out of the PA is 0.762mm wide with a 0.5mm gap, which is about
19 ohms.  But the PA output is low impedance, so that matches better.

For the higher power traces, for RF impedance it would be better to
use a wider trace higher over ground.  If you used layer 3 as the
ground plane you could get 1.1mm over 0.639mm.  That would reduce the
loss in the traces around 5 times, from probably in 0.0009dB/mm to
.0002dB/mm.  That presents a number of problems, though, with
component size and routing.  The distances are so small that the loss
is really negligible, and most of the distance traveled by the signal
is in the components, not on the traces.

Vias are all 0.254mm holes with 0.508 pads (0.127mm annular rings) and
0.2032 clearance (.9144mm opening for the via).  There's some
trickiness played with zones to get the clearance around the vias what
we want in the high power RF section.

# RF Power Output Considerations

The PA can output up to 2W of power per spec, and it operates at
slightly more than 50% efficiency when operating in class AB mode.
It's a little more efficient for class C, but from measurement,
nowhere near close to 80% that might be achievable with class C.
Running it in class C would involve redesigning the networks on the
output of the PA.  If you wanted to go class C, a different device
would probably be better.

That means to transmit at 2W, it would need ~4W of power, or 800ma of
current.  The current limiter on the PA limits it to 810ma, so it can
do full output power.  The DAC driving the bias can control the power
usage.

The power output chain should have ~1db of loss, putting us at
32dBm, or around 1.6W.

# Directional Coupler

There is a broadside directional coupler on the output of the TX
filter for measuring forward and reverse power.  This is a broadside
coupler, there is a ground above (top layer) and a ground below
(bottom layer) and the two coupled lines between the ground planes
1.506mm apart.  This source line is on layer 3 and the coupled line is
on layer 4, they are 0.218mm apart.  Each line is 0.38mm wide.

I put this into a number of broadside coupling calculators on the
internet, and I got all kinds of different answers, and none made any
sense.  This includes:
https://www.electronicsforu.com/special/broadside-coupled-stripline-impedance-calculator,
https://www.elektroda.com/calculators/pcb-impedance-calculator-broad-coupled-stripline
Saturn PCB, and the Pozar equations (which I know wouldn't work, as
they make assumptions that didn't apply here), and some others.

So I had Claude look at it, and it was able to create a program that
allows calculation of these parameters accurately.  The coupling is
reasonable based upon the version 3 board measurements, and the
program validates itself against know good values.

This program is in the "sim" directory and named
"broadside_coupler.py".  Instructions are in the program code.

I used this to calculate a proper coupler.  So I'm pretty sure the
directional coupler is correct now.  The directional coupler is
explained in the directional\_coupler.ltx document in the sim
directory.  It's not terribly accurate.  Forward power is probably ok,
and reverse power is good enough to know if you have a decent working
antenna on the other end.

I found an online field solver at https://hforsten.com/field_solver.html
which gives results somewhat close to what the broadside coupler program
has.  After talking to Claude a bit about this, the program it generated
doesn't take into account the trace thickness, 0.035mm in this case.

Setting the thickness in the field solver to a very small value gave
almost the same values as Claude's program, so that's probably the issue.
Switch the widths to what the field solver said to get to 50 ohms Z0,
0.38mm.  Coupling remains close to -30dB.

There is a program in the sim directory, Z0o\_Z0e\_to\_Z0\_k.py, that
takes the Z0\_even, Z0\_odd, the coupled trace length, frequency, and
Er and calculates the input impedance and coupling.

# Power Control and Sequencing

The power control on the board is fairly simple.  On power up, power
comes in through VSYS, goes through an inductor, and goes to +5Vext,
which is always powered on.  This powers a few things directly, but
runs to +5V through a current limiter.  3.3V comes in to REG\_3V3 from
the bus and that goes through a current limiter to +3.3V.

The TPS62A02 takes +3.3V and will start supplying 1.2V to
REG\_1V2.  It will also pull the Power\_Reset\_N pin low until their
power is good, and that point they will not pull the reset line low
any more (they are open drain).

The STWD100NYWY3F hardware watchdog will power up at that time, but
the POWER\_ENABLE pin from it will be pulled high and should remain
high for 1 second.

The TPS259474 and MAX4995AAUT current limiting chips will start
supplying power to the rest of the board once they detect that power
is good.

All the chips driving the Power\_Reset\_N line have power sensors, if
any of them sense that the power is bad they will pull that line down
low.

When the processor is in reset and the default settings on the
PA\_PWR\_EN, AX5043\_PWR\_EN, and LNA\_ENABLE are pulled low (and
they have pull downs, too, so that they are disabled even when the
main power is disabled), so all power to the RF elements will be
off.

A HW\_POWER\_OFF\_N comes in from the PC104 connector; if that is
pulled low it will power off everything on the board except for the
devices on +5Vext.  It does this by disabling the 3.3V current limiter
regulators.  When 3.3V is off, the current limiters controlling power
to the PA, AX5043s, and LNA will be powered off.

The LNA can be optionally configured to always be on when +5Vext is
available by populating R164 and removing R34 and R165.  This can be
useful if a receive channel is routed to another board and the LNA
needs to always be powered.

There is also a hardware watchdog, as mentioned before.  The processor
must toggle the FEED\_WATCHDOG line at least once a second.  If it
fails to do that, the 3.3V current limiter will be disabled cutting
power to the processor and all digital components.  This will result
in everything else being powered off (except the devices on +5Vext and
+3.3VAL).  After 200ms, the watchdog chip will enable power again.

To power up and enable the RF section, the processor must first make
sure all the AX5043 enable lines are pulled high to disable them.
This is not the default (some are low and some are high by default),
but it doesn't matter because they are powered off at the main,
anyway.  The processor then can drive AX5043\_PWR\_EN high to enable
the power to all AX5043s.  The processor can then drive the individual
AX5043 enables high to individually power them on.  Then the processor
can drive PA\_PWR\_EN high to power on the PA and LNA\_ENABLE high
to power on the LNA.

# Active/Standby

The board has circuitry to allow it to operate in an active/standby
configuration, either hot standby or cold standby.

As discussed in the "Fault Tolerance Improvement of MTTF" section in
the ICD, hot standby does not gain as much as you might imagine to the
improvement of mean time to a full failure.  You should probably
design for a cold standby situation, but hot standby is still
discussed.

## Cold Standby

Upon power up, both boards will be powered.  For a cold standby, the
boards will decide which one will be operational and power down the
other board.

Generally you would pick board1 to be the normal operational board.
Board1 will come up; if it determines that it is operational then it
will power down board2.  Board2 will come up and if it determines that
board1 is operational it won't do anything and wait to be powered
down.  If board2 decides board1 is not operational, or if it waits too
long to be powered off (only possible if board1 is not operational)
then board2 will power off board1 and take over.

In this configuration, MRAM will not be synced, so if one board takes
over from another, all state will be lost.  You could design it to
transfer critical state information at times by powering up the
inactive board and sending the data over CAN.

The active board holds the power-off to the other board and ACTIVE
lines asserted continuously in this mode; see the Fault Tolerance
section of the ICD for why U24 should be the space-rated part.

## Hot Active/Standby State Machine

The logic below is for the board being active or not.  For instance,
if OTHER\_FAULT is low, then it is true.  These are all this way
since they are all negative logic.  This is only used if the active
state is not externally controlled.

The boards will switch activity periodically to test the other board.

  - PowerUp:

    - !OTHER\_PRESENCE\_N -> ActiveOtherBoardNotPresent
    - OTHER\_PRESENCE\_N && OTHER\_ACTIVE -> Inactive
    - OTHER\_PRESENCE\_N && !OTHER\_ACTIVE && !IAmBoard2 -> ActiveOtherBoardPresent
    - OTHER\_PRESENCE\_N && !OTHER\_ACTIVE && IAmBoard2 -> InactiveWaitActivate
      - start timer

  - Inactive:
    - OTHER\_FAULT -> ActiveOtherBoardPresent
      - power cycle other board.
    - !OTHER\_ACTIVE -> ActiveOtherBoardPresent
    - !OTHER\_PRESENCE\_N -> ActiveOtherBoardNotPresent
      - log presence issue

  - InactiveWaitActivate:
    - OTHER\_FAULT -> ActiveOtherBoardPresent
      - stop timer
      - power cycle other board.
    - OTHER\_ACTIVE -> Inactive
      - stop timer
    - !OTHER\_ACTIVE && timeout -> ActiveOtherBoardPresent
    - !OTHER\_PRESENCE\_N -> ActiveOtherBoardNotPresent
      - stop timer
      - log presence issue

  - ActiveOtherBoardPresent:
    - OTHER\_FAULT -> ActiveOtherBoardPresent
      - power cycle other board.
    - OTHER\_ACTIVE -> Inactive
    - !OTHER\_PRESENCE\_N -> ActiveOtherBoardNotPresent
      - log presence issue

  - ActiveOtherBoardNotPresent:
    - OTHER\_PRESENCE\_N -> ActiveOtherBoardPresent
      - log presence issue

Note that except for power up, transitions based on OTHER\_PRESENCE\_N
should never happen.  These should be logged.

FIXME - There needs to be some synchronization handling added to this.

FIXME - Some sort of handling needs to be added in the case that the
other board is determined to be faulty.

FIXME - May need to debounce some of these lines.

FIXME - For a controlled activity switch, it probably needs to be
handled by messaging and the hardware lines are used to do the final
switch.

# Pictures of KiCad Output Generation Windows and Board Stack

First the board stack:
![Alt text](BoardStack.png)

The Gerber setup window:
![Alt text](GerberWindow.png)

The Drill File window:
![Alt text](DrillFileWindow.png)

The Placement window:
![Alt text](PlacementWindow.png)
