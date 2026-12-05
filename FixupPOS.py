#!/usr/bin/python3

# This program read a Kicad PCL (POS) output from stdin or from a file
# supplied on the command line and generates a PCL suitable for JLCPCB
# on standard output.  This involves rearranging the columns and
# changing the column names, and removing parts that are not fitted.
#
# The PCL file must be in CSV format.  Export it from KiCad *without*
# excluding DNP parts; this program takes out the parts that are not
# fitted, using the PCB file (PacSat_AFSK.kicad_pcb by default, or
# given with -pcb) and the board configuration options from
# BoardConfig.py (run "./BoardConfig.py -help" for the list).
# Without configuration options, the schematic's DNP settings are
# used.

import sys
import csv
import BoardConfig

try:
    (config, args) = BoardConfig.parse_args(sys.argv[1:])
except BoardConfig.ConfigError as e:
    sys.stderr.write(str(e) + "\n")
    sys.exit(1)
    pass

infn = None
pcbfn = None
i = 0
while i < len(args):
    a = args[i]
    if a == '-pcb':
        i += 1
        if i >= len(args):
            sys.stderr.write("-pcb needs a file name\n")
            sys.exit(1)
            pass
        pcbfn = args[i]
    elif a == '-space':
        # Only affects the BOM; accepted so the same options can be
        # given to both programs.
        pass
    elif a in ('-help', '--help', '-h'):
        print("Usage: FixupPOS.py [-pcb file.kicad_pcb] [options]"
              " [pos.csv] >out.csv")
        print(BoardConfig.option_help())
        sys.exit(0)
    elif a.startswith('-') and a != '-':
        sys.stderr.write("Unknown flag: " + a + "\n")
        sys.exit(1)
    elif infn is None:
        infn = a
    else:
        sys.stderr.write("Too many filenames given\n")
        sys.exit(1)
        pass
    i += 1
    pass

try:
    parts = BoardConfig.read_pcb(pcbfn)
    fitted = BoardConfig.resolve(config, parts)
except BoardConfig.ConfigError as e:
    sys.stderr.write(str(e) + "\n")
    sys.exit(1)
    pass

if infn is not None and infn != '-':
    f = open(infn)
else:
    f = sys.stdin

cf = csv.reader(f)
line = cf.__next__()
if len(line) != 7:
    sys.stderr.write("First line doesn't have 7 values, doesn't appear to be"
                     + " a Kicad POS output")
    sys.exit(1)
    pass

expected_first_line = 'Ref,Val,Package,PosX,PosY,Rot,Side'.split(",")
for i in range(0, len(expected_first_line)):
    if line[i] != expected_first_line[i]:
        sys.stderr.write("First line pos %d: Expected %s, got %s" %
                         (i, expected_first_line[i], line[i]))
        sys.exit(1)
        pass
    pass

rows = []
seen = set()
lineno = 1
for line in cf:
    lineno += 1
    if len(line) != 7:
        sys.stderr.write("Line %s doesn't have 7 values, it has %d" %
                         (lineno, len(line)))
        sys.exit(1)
        pass
    ref = line[0]
    seen.add(ref)
    # Drop BOM parts that are not fitted.  Anything else (fiducials
    # and such) is passed through as before.
    if ref in parts and parts[ref].in_bom and ref not in fitted:
        continue
    rows.append(line)
    pass

# A fitted part missing from the input means KiCad left it out, most
# likely because the export excluded DNP parts.  Only check through
# hole parts if the export included them.
has_tht = any(ref in parts and not parts[ref].smd for ref in seen)
missing = [ref for ref in fitted
           if (parts[ref].smd or has_tht) and parts[ref].in_pos
           and ref not in seen and parts[ref].value != 'TestPoint']
if missing:
    missing.sort(key=BoardConfig.natural_key)
    sys.stderr.write("Fitted parts missing from the position file: "
                     + ' '.join(missing) + "\n"
                     + "Export it from KiCad without excluding DNP parts.\n")
    sys.exit(1)
    pass

ocf = csv.writer(sys.stdout)
ocf.writerow(('Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'))
for line in rows:
    rotation = int(float(line[5]))
    ocf.writerow((line[0], line[3], line[4], line[6], rotation))
    pass
