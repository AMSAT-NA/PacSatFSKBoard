#!/usr/bin/python3

# This program generates a BOM suitable for JLCPCB, in XLS or CSV
# format.  The input is either the KiCad PCB file (preferred) or a
# KiCad BOM CSV export.  This involves rearranging the columns,
# changing the column names, renaming some footprints, and looking up
# part numbers.
#
# With the PCB file as input, the board configuration options in
# BoardConfig.py may be given to select which parts are fitted (run
# "./BoardConfig.py -help" for the list).  Without them, the
# schematic's DNP settings are used.  The configuration options can't
# be used with a CSV input, because KiCad leaves DNP parts out of its
# BOM export.
#
# If the output file name is "-", the BOM is written to standard
# output in CSV format.  Messages always go to standard error.

import sys
import csv
import BoardConfig

infn = None
outfn = None
use_space = False
value_in_comment = False
find_unused = False

unknown_components = []

try:
    (config, args) = BoardConfig.parse_args(sys.argv[1:])
except BoardConfig.ConfigError as e:
    sys.stderr.write(str(e) + "\n")
    sys.exit(1)
    pass

in_flags = True
for i in args:
    if in_flags and i.startswith('-'):
        if i == '--':
            in_flags = False
        elif i == '-space':
            use_space = True
        elif i == '-unused':
            find_unused = True
        elif i == '-value-in-comment':
            value_in_comment = True
        elif i in ('-help', '--help', '-h'):
            print("Usage: FixupBOM.py [options] <PacSat_AFSK.kicad_pcb|"
                  "bom.csv> <out.csv|out.xls|out.xlsx|->")
            print("  -space             Use space-rated/low outgassing parts")
            print("  -unused            List unused part number entries")
            print("  -value-in-comment  Add the value to the part number")
            print(BoardConfig.option_help())
            sys.exit(0)
        else:
            sys.stderr.write("Unknown flag: " + i + "\n")
            sys.exit(1)
            pass
        pass
    else:
        in_flags = False
        if infn is None:
            infn = i
        elif outfn is None:
            outfn = i
        else:
            sys.stderr.write("Too many filenames given\n")
            sys.exit(1)
            pass
        pass
    pass

if outfn is None:
    sys.stderr.write("No input (PCB or CSV BOM) file and XLS/CSV output"
                     " file given\n")
    sys.exit(1)
    pass

if infn.endswith(".kicad_pcb"):
    from_pcb = True
elif infn.endswith(".csv"):
    from_pcb = False
    if config is not None:
        sys.stderr.write("Board configuration options need the"
                         " .kicad_pcb file as input\n")
        sys.exit(1)
        pass
    pass
else:
    sys.stderr.write("First file doesn't end in '.kicad_pcb' or '.csv': "
                     + infn + "\n")
    sys.exit(1)
    pass

do_xls = True
if outfn == "-" or outfn.endswith(".csv"):
    do_xls = False
elif not outfn.endswith(".xls") and not outfn.endswith(".xlsx"):
    sys.stderr.write("Second file doesn't end in '.xls' or '.xlsx' or '.csv'"
                     " and isn't '-': " + outfn + "\n")
    sys.exit(1)

# Read the input into a list of (designators, footprint, quantity,
# value) rows.
bom_rows = []
if from_pcb:
    try:
        parts = BoardConfig.read_pcb(infn)
        fitted = BoardConfig.resolve(config, parts)
    except BoardConfig.ConfigError as e:
        sys.stderr.write(str(e) + "\n")
        sys.exit(1)
        pass
    groups = {}
    for ref in fitted:
        key = (fitted[ref], parts[ref].footprint)
        groups.setdefault(key, []).append(ref)
        pass
    for (value, footprint), refs in groups.items():
        refs.sort(key=BoardConfig.natural_key)
        bom_rows.append((', '.join(refs), footprint, str(len(refs)), value))
        pass
    bom_rows.sort(key=lambda r: BoardConfig.natural_key(r[0].split(',')[0]))
else:
    f = open(infn)

    cf = csv.reader(f, delimiter=';')
    line = cf.__next__()
    if len(line) != 7:
        sys.stderr.write("First line doesn't have 7 values, doesn't appear"
                         + " to be a Kicad BOM output")
        sys.exit(1)
        pass

    expected_first_line = 'Id;Designator;Footprint;Quantity;Designation;Supplier and ref;'.split(";")
    for i in range(0, len(expected_first_line)):
        if line[i] != expected_first_line[i]:
            sys.stderr.write("First line pos %d: Expected %s, got %s" %
                             (i, expected_first_line[i], line[i]))
            sys.exit(1)
            pass
        pass

    lineno = 1
    for line in cf:
        lineno += 1
        if len(line) != 8:
            sys.stderr.write("Line %s doesn't have 8 values, it has %d" %
                             (lineno, len(line)));
            sys.exit(1)
            pass
        bom_rows.append((line[1], line[2], line[3], line[4]))
        pass
    pass

footprint_xlats = {
    'R_0402_1005Metric': '0402',
    'R_0603_1608Metric': '0603',
    'R_0805_2012Metric': '0805',
    'R_1206_3216Metric': '1206',
    'C_0402_1005Metric': '0402',
    'C_0603_1608Metric': '0603',
    'C_0805_2012Metric': '0805',
    'C_1206_3216Metric': '1206',
    'L_0402_1005Metric': '0402',
    'L_0603_1608Metric': '0603',
    'L_0805_2012Metric': '0805',
    'L_1206_3216Metric': '1206',
    'D_0603_1608Metric': '0603',
    'D_SOD_323':         'SOD-323',
    'D_SOD_882':         'SOD-882',

    'C_0603_1608Metric_Pad1.08x0.95mm_HandSolder': '0603',
    'C_0805_2012Metric_Pad1.18x1.45mm_HandSolder': '0805',
    'R_0603_1608Metric_Pad0.98x0.95mm_HandSolder': '0603',
    'R_1206_3216Metric_Pad1.30x1.75mm_HandSolder': '1206',
    'L_0603_1608Metric_Pad1.05x0.95mm_HandSolder': '0603',
    'C_0402_1005Metric_Pad0.74x0.62mm_HandSolder': '0402',
    'LED_0603_1608Metric_Pad1.05x0.95mm_HandSolder': '0603',
    'C_1206_3216Metric_Pad1.33x1.80mm_HandSolder': '1206',
    'L_1210_3225Metric_Pad1.42x2.65mm_HandSolder': '1210',
    'C_1210_3225Metric_Pad1.33x2.70mm_HandSolder': '1210',
    'L_0402_1005Metric_Pad0.77x0.64mm_HandSolder': '0402',
    'R_0402_1005Metric_Pad0.72x0.64mm_HandSolder': '0402',
    'L_0805_2012Metric_Pad1.05x1.20mm_HandSolder': '0805',

    'SOT-23-5_HandSoldering': 'SOT-23-5',
    'SOT-23-6_HandSoldering': 'SOT-23-6',
}
def xlat_footprint(s):
    if s in footprint_xlats:
        return footprint_xlats[s]
    return s

# Mostly Coilcraft parts.  All are automotive certified and have
# somewhat higher Q values than the Murata parts.
value_to_partnum_xlats_1 = {
    # Part History:
    # Was a Coilcraft 0402DC-1N0XJRW, but a zero-ohm resistor along
    # with a little trace is 1nH.
    ('0Ω (1nH)',     	'0402'): ('Panasonic',	'ERJ-2GE0R00X'),

    # Another jumper+trace being used for a small inductor.
    ('0Ω (1nH)',	'0603'): ('Vishay Dale', 'CRCW06030000Z0EAHP'),

    ('3.0nH 2%',	'0402'): ('Coilcraft',	'0402DC-3N0XGRW'),
    ('4.7nH 2%',        '0402'): ('Coilcraft',  '0402DC-4N7XGRW'),
    ('6.2nH 2%',        '0402'): ('Coilcraft',  '0402DC-6N2XGRW'),
    ('12nH 2%', 	'0402'): ('Coilcraft',	'0402DC-12NXGRW'),
    ('16nH 2%', 	'0402'): ('Coilcraft',	'0402DC-16NXGRW'),
    ('20nH 2%', 	'0402'): ('Coilcraft',	'0402DC-20NXGRW'),
    ('27nH 2%', 	'0603'): ('Coilcraft',	'0603DC-27NXGRW'),
    ('39nH 2%', 	'0603'): ('Coilcraft',	'0603DC-39NXGRW'),
    ('43nH 2%', 	'0603'): ('Coilcraft',	'0603DC-43NXGRW'),
    ('16nH 2%', 	'0603'): ('Coilcraft',	'0603DC-16NXGRW'),
    ('18nH 2%', 	'0603'): ('Coilcraft',	'0603DC-18NXGRW'),
    ('68nH',    	'0603'): ('Coilcraft',	'0603DC-68NXJRW'),
    ('75nH 2%', 	'0603'): ('Coilcraft',	'0603DC-75NXGRW'),
    ('100nH',   	'0603'): ('Coilcraft',	'0603DC-R10XJRW'),
    ('47nH 2%', 	'0805'): ('Coilcraft',	'0805HP-47NXGRC'),
    ('47nH I>1A',       '0805'): ('Coilcraft',	'0805HP-47NXGRC'),
    ('91nH 2%', 	'0805'): ('Coilcraft',	'0805CS-910XGRC'),
    ('100nH 2%', 	'0805'): ('Coilcraft',	'0805CS-101XGRC'),
    ('180nH 2%',	'0805'): ('Coilcraft',	'0805CS-181XGRC'),
    ('220nH 2%',	'0805'): ('Coilcraft',	'0805CS-221XGRC'),
    ('470nH 2%',        '0805'): ('Coilcraft',  '0805CS-471XGRC'),
    ('470nH',   	'0805'): ('Coilcraft',	'0805CS-471XGRC'),
    ('1uH',  'IND_XAL4020_COC'): ('Coilcraft',  'XAL4020-102MEC'),
    ('1uH',  'IND_EPL2010_COC'): ('Coilcraft',	'EPL2010-102MLC'),
    ('3.3uH','IND_EPL2010_COC'): ('Coilcraft',	'EPL2010-332MLC'),

    # Ferrite beads
    ('1kΩ@100MHz',	'0603'): ('Laird-Signal',	'MI0603J102R-10'),
    ('1kΩ@100MHz',	'0805'): ('Laird-Signal',	'MI0805J102R-10'),
}

# Space rated inductors and other parts
value_to_partnum_xlats_1a = {

    # Part History:
    # Was a Coilcraft AR235RAG1N0JPZ, but a zero-ohm resistor along
    # with a little trace is 1nH.
    ('0Ω (1nH)',     	'0402'): ('Panasonic',	'ERJ-2GE0R00X'),

    # Another jumper+trace being used for a small inductor.
    ('0Ω (1nH)',	'0603'): ('Vishay Dale', 'CRCW06030000Z0EAHP'),

    ('3.0nH 2%',	'0402'): ('Coilcraft',	'AR235RAQ3N0GPZ'),
    ('4.7nH 2%',        '0402'): ('Coilcraft',  'AR235RAG4N7GPZ'),
    ('6.2nH 2%',        '0402'): ('Coilcraft',  'AR235RAG6N2GPZ'),
    ('12nH 2%', 	'0402'): ('Coilcraft',	'AR235RAG12NGPZ'),
    ('16nH 2%', 	'0402'): ('Coilcraft',	'AR235RAG16NGPZ'),
    ('16nH 2%', 	'0603'): ('Coilcraft',	'AR312RAG16NGPZ'),
    ('18nH 2%', 	'0603'): ('Coilcraft',	'AR312RAG18NGPZ'),
    ('20nH 2%', 	'0402'): ('Coilcraft',	'AR235RAG20NGPZ'),
    ('27nH 2%', 	'0603'): ('Coilcraft',	'AR312RAG27NGPZ'),
    ('39nH 2%', 	'0603'): ('Coilcraft',	'AR312RAG39NGPZ'),
    ('43nH 2%', 	'0603'): ('Coilcraft',	'AR312RAG43NGPZ'),
    ('68nH',    	'0603'): ('Coilcraft',	'AR312RAG68NJPZ'),
    ('75nH 2%', 	'0603'): ('Coilcraft',	'AR312RAG75NGPZ'),
    ('100nH 2%', 	'0805'): ('Coilcraft',	'AR336RAA101GPZ'),
    ('100nH',   	'0603'): ('Coilcraft',	'AR312RAGR10JPZ'),
    ('47nH 2%', 	'0805'): ('Coilcraft',	'AR336RAA470GPZ'),
    ('47nH I>1A',       '0805'): ('Coilcraft',	'AR336RAA470GPZ'),
    ('91nH 2%', 	'0805'): ('Coilcraft',	'AR336RAA910GPZ'),
    ('180nH 2%',	'0805'): ('Coilcraft',	'AR336RAA181GPZ'),
    ('220nH 2%',	'0805'): ('Coilcraft',	'AR336RAA221GPZ'),
    ('470nH 2%',   	'0805'): ('Coilcraft',	'AR336RAA471GPZ'),
    ('470nH',   	'0805'): ('Coilcraft',	'AR336RAA471JPZ'),
    ('1uH',  'IND_XAL4020_COC'): ('Coilcraft',  'AE465PYA102MSZ'),
    ('1uH',  'IND_EPL2010_COC'): ('Coilcraft',	'AE338PZA102MPZ'),
    ('3.3uH','IND_EPL2010_COC'): ('Coilcraft',	'AE338PZA332MPZ'),

    # Ferrite beads
    ('1kΩ@100MHz',	'0603'): ('Vanguard',	'RFB0603-102KS-4'),
    ('1kΩ@100MHz',	'0805'): ('Vanguard',	'RFB0805-102KS-4'),

    # Critical chips
    ('CLVC1G08BMDBVREP', 'SOT-23-5'): ('TI', 'SN54SC1G08MDBVTSEP'),
    ('SN74LV6T06PWREP', 'TSSOP14_PW_TEX'): ('TI', 'SN54SC6T06MPWTSEP'),
    ('LT3045IMSE-1-PBF', 'MSE_12_ADI'): ('Analog', 'RHP51000IMSE-CSL#PBF'),
}

# General passive parts.
value_to_partnum_xlats_2 = {
    # Power inductors.
    ('1uH',   'L_Murata_DFE201610P'): ('Murata',	'DFE201612PD-1R0M'),
    ('3.3uH', '1210'):                ('Murata',	'DFE322520FD-3R3M'),

    ('6.8pF',		'0402'): ('Murata',     'GCM1555C1H6R8BA16J'),
    ('10pF',		'0402'): ('Murata',	'GCM1555C1H100JA16D'),
    ('100pF',		'0402'): ('Murata',	'GCM1555C1H101JA16D'),
    ('100pF',		'0603'): ('Murata',	'GCM1885C1H101JA16D'),
    ('1nF',		'0402'): ('Murata',	'GCM1555C1H102JA16D'),
    ('2.2nF',		'0603'): ('Murata',	'GCM1885C1H222JA16D'),
    ('3.3nF',		'0603'): ('Murata',	'GCM1885C1H332JA16D'),
    ('4.7nF',		'0402'): ('Kyocera',	'04025C472J4T2A'),
    ('10nF',		'0402'): ('Murata',	'GCM155R71H103KA55D'),
    ('33nF',		'0402'): ('Murata',	'GCM155R71E333KA55D'),
    ('100nF',		'0402'): ('Murata',	'GCM155R71C104KA55D'),
    ('0.47uF',          '0603'): ('Murata',     'GCM188R71E474KA64J'),
    ('1uF',		'0603'): ('Murata',	'GCM188R71C105KA64J'),
    ('1uF',		'0805'): ('Murata',	'GCM21BR71E105KA56L'),
    ('4.7uF',		'0805'): ('Murata',	'GCM21BR71C475KA73L'),
    ('10uF 16V',	'0805'): ('TDK',	'CGA4J1X7S1C106K125AE'),
    ('10uF 16V',	'1206'): ('Murata',	'GCM31CR71C106KA64L'),

    # Part history:
    # Was a GCM31CC71C226ME36K, which was not available.  Had to move
    # from a 1206 to a 1210 part.
    ('22uF 16V',	'1210'): ('Murata',	'GCM32EC71E226KE36L'),

    # Part history:
    # Was a GRT31CR61A476KE13L, an X5R part (85C max).  Substituted
    # an X6S part (105C max) for the higher temperature rating.
    ('47uF 10V',	'1206'): ('TDK',	'C3216X6S1A476M160AC'),

    ('0.5pF ±0.05',	'0402'): ('Murata',	'GCM1555C1HR50WA16D'),
    ('0.6pF ±0.05 30V',	'0402'): ('Murata',	'GCM1555C1HR60WA16D'),
    ('1pF ±0.05',  	'0402'): ('Murata',	'GCQ1555C1H1R0WB01D'),
    ('2.0pF ±0.05 30V',	'0402'): ('Murata',	'GCQ1555C1H2R0WB01D'),
    ('2.3pF ±0.05 30V',	'0402'): ('Murata',	'GCQ1555C1H2R3WB01D'),
    ('3.4pF ±0.05',	'0402'): ('Murata',	'GCQ1555C1H3R4WB01D'),
    ('3.4pF ±0.05 30V',	'0402'): ('Murata',	'GCQ1555C1H3R4WB01D'),
    ('4.3pF ±0.05',	'0402'): ('Murata',	'GCQ1555C1H4R3WB01D'),
    ('5.1pF ±0.05',	'0402'): ('Murata',	'GCQ1555C1H5R1WB01D'),
    ('5.4pF ±0.05 30V',	'0402'): ('Murata',	'GCQ1555C1H5R4WB01D'),

    ('5.6pF ±0.05',	'0402'): ('Murata',	'GCQ1555C1H5R6WB01D'),
    ('6.4pF ±0.1 30V',	'0402'): ('Murata',	'GCQ1555C1H6R4BB01D'),
    ('6.5pF ±0.1',	'0402'): ('Murata',	'GCQ1555C1H6R5BB01D'),
    ('6.8pF ±0.1',	'0402'): ('Murata',	'GCQ1555C1H6R8BB01D'),
    ('11pF 1%', 	'0402'): ('Murata',	'GCQ1555C1H110FB01D'),
    ('11pF 1% 30V', 	'0402'): ('Murata',	'GCQ1555C1H110FB01D'),
    ('12pF 1%', 	'0402'): ('Murata',	'GCQ1555C1H120FB01D'),
    ('15pF 1%', 	'0402'): ('Murata',	'GCQ1555C1H150FB01D'),
    ('16pF 1% 30V', 	'0402'): ('Murata',	'GCQ1555C1H160FB01D'),
    ('22pF 1%', 	'0402'): ('Murata',	'GCQ1555C1H220FB01D'),
    ('27pF 1%', 	'0402'): ('Murata',	'GCQ1555C1H270FB01D'),
    ('36pF 1%', 	'0402'): ('Murata',	'GRT1555C1H360FA02D'),
    ('47pF 1%', 	'0402'): ('Murata',	'GRT1555C1H470FA02D'),
    ('68pF 1%', 	'0402'): ('Murata',	'GCM1555C1H680FA16D'),

    ('0Ω',	'0402'): ('Panasonic',	'ERJ-2GE0R00X'),
    ('1Ω',	'0402'): ('Wurth Electronik', '560112110076'),
    ('1Ω',	'0603'): ('Panasonic',	'ERJ-UP3F1R00V'),
    ('2.2Ω',	'0402'): ('Vishay Dale','CRCW04022R20FKED'),
    ('4.7Ω',	'0402'): ('Panasonic',	'ERJ-S02F4R70X'),
    ('10Ω',	'0402'): ('Panasonic',	'ERA-2AKD100X'),
    ('22Ω',	'0402'): ('Panasonic',	'ERA-2AKD220X'),
    ('33Ω',	'0402'): ('Wurth Electronik', '560112110004'),
    ('50Ω',	'0402'): ('Panasonic',	'ERA-2AED49R9X'),
    ('61.9Ω',	'0402'): ('Panasonic',	'ERA-2AEB61R9X'),
    ('130Ω 0.2W','0402'): ('Panasonic',	'ERJ-PA2F1300X'),
    ('280Ω 0.2W','0603'): ('Panasonic',	'ERJ-PA3F2800V'),
    ('330Ω',    '0402'): ('Wurth Electronik', '560112110231'),
    ('470Ω',	'0402'): ('Panasonic',	'ERA-2AED471X'),
    ('549Ω 1%',	'0402'): ('Panasonic',	'ERJ-3EKF5490V'),
    ('1kΩ',	'0402'): ('Panasonic',	'ERJ-PA2F1001X'),
    ('1.1kΩ 1%','0402'): ('Panasonic',	'ERA-2AED112X'),
    ('2kΩ',     '0402'): ('Panasonic',  'ERA-2AED202X'),
    ('2.2kΩ',   '0402'): ('Wurth Electronik', '560112110087'),
    ('4.7kΩ',	'0402'): ('Panasonic',	'ERJ-PA2F4701X'),
    ('10kΩ',    '0402'): ('Panasonic',  'ERA-2AED103X'),
    ('15kΩ 1%', '0402'): ('Panasonic',  'ERA-2AED153X'),
    ('18kΩ',	'0402'): ('Panasonic',	'ERA-2AED183X'),
    ('20kΩ 1%', '0402'): ('Panasonic', 'ERA-2AED203X'),
    ('43kΩ 1%', '0402'): ('Panasonic', 'ERA-2AED433X'),
    ('47kΩ',	'0402'): ('Panasonic',	'ERA-2AED473X'),
    ('100kΩ',	'0402'): ('Wurth Electronik', '560112110019'),
    ('330kΩ',	'0402'): ('Wurth Electronik', '560112110088'),

    #Part History
    # Substituted from a ERJ-U02J514X.  The new part is not
    # anti-sulfur and is 5% instead of 1%, but those are not important
    # for this application.
    ('510kΩ',	'0402'): ('Panasonic',	'ERJ-2GEJ514X'),

    ('1MΩ',	'0402'): ('Panasonic',	'ERJ-U02J105X'),

    # Part History
    # Was a CSFA0603ZT0R00, but that is unobtainable.
    ('0Ω',	'0603'): ('Vishay Dale', 'CRCW06030000Z0EAHP'),

    ('2.4kΩ',	'0603'): ('Wurth Electronik',	'560112116061'),
    ('3kΩ',	'0603'): ('Panasonic',	'ERJ-UP3F3001V'),
    ('0.22Ω',	'0603'): ('Panasonic',	'ERJ-3RQFR22V'),

    ('0Ω metal',        '0402'): ('Rohm',      'PMR01ZZPJ000'),
    ('277Ω 0.1%',	'0402'): ('KOA Speer', 'RN73R1ETTP2770B25'),
    ('1.8kΩ 1%',	'0402'): ('Panasonic', 'ERJ-2RKF1801X'),
    ('3.32kΩ 1%',	'0402'): ('Panasonic', 'ERJ-2RKF3321X'),
    ('3.0kΩ 1%',	'0402'): ('Panasonic', 'ERJ-2RKF3001X'),
    ('4.12kΩ 1%',       '0402'): ('Panasonic', 'ERJ-2RKF4121X'),
    ('5.1kΩ 1%',        '0402'): ('Panasonic', 'ERJ-2RKF5101X'),
    ('10kΩ 1%', 	'0402'): ('Panasonic', 'ERJ-PA2F1002X'),
    ('33.2kΩ 1%',	'0402'): ('Panasonic', 'ERJ-2RKF3322X'),
    ('45.3kΩ 1%',	'0402'): ('Panasonic', 'ERJ-2RKF4532X'),
    ('47kΩ 1%', 	'0402'): ('Panasonic', 'ERA-2AED473X'),
    ('68kΩ 1%', 	'0402'): ('Panasonic', 'ERA-2AED683X'),
    ('95.3kΩ 1%',       '0402'): ('Panasonic', 'ERJ-2RKF9532X'),
    ('100kΩ 1%',	'0402'): ('Panasonic', 'ERJ-2RKF1003X'),
    ('143kΩ 1%',	'0402'): ('Panasonic', 'ERJ-2RKF1433X'),
    ('287kΩ 1%',        '0402'): ('Panasonic', 'ERJ-2RKF2873X'),
    ('576kΩ 1%',        '0402'): ('Panasonic', 'ERJ-2RKF5763X'),

    # Zener diode
    ('1.8V',	'D_SOD-523'): ('onsemi',	'MM5Z4678T5G'),

    ('BLUE LED', '0603'): ('Rohm', 'SMLD12BN1WT86C'),
    ('RED LED', '0603'): ('Rohm', 'CSL0902UT1C'),
    ('YELLOW LED', '0603'): ('Rohm', 'CSL0901YT1C'),
    ('GREEN LED', '0603'): ('Rohm', 'CSL0902ET1'),

    ('32.768kHz', 'Crystal_SMD_EuroQuartz_EQ161-2Pin_3.2x1.5mm'): ('Abracon', 'ABS07AIG-32.768KHZ-6-1-T'),

    ('NTCG103JF103FTDS 10kΩ@25C', '0402'): ('TDK', 'NTCG103JF103FTDS'),
}

other_components = {
    ('LMK1C1106-Q1', 'Texas_HTSSOP-14-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask3.155x3.255mm'): None,
    ('MAX31331TETB+', 'TDFN-10-1EP_3x3mm_P0.5mm_EP0.9x2mm'): None,
    ('AS3016204-0108X0PSAY', 'SOIC-8_5.3x5.3mm_P1.27mm'): None,

    # Part history:
    # Was a BAV116WSQ-7, but that was not obtainable.  The difference
    # between the automotive and non-automotive part is negligible.
    ('BAV116WSQ-7', 'D_SOD-323F'): ('Diodes, Inc', 'BAV116WS-7'),

    ('QPL9547', 'DFN-8-1EP_2x2mm_P0.5mm_EP0.8x1.6mm'): ('Qorvo', 'QPL9547TR7'),
    ('AX5043', 'QFN28'): None,
    ('TMS570LS0914APGEQQ1', 'TQFP-144_20x20mm_Pitch0.5mm'): ('TI', 'TMS5700914APGEQQ1'),
    ('2118706-4', 'TE_2118714-2'): None,
    ('SN3257QDYYRQ1', 'DYY0016A'): None,
    ('TCAN1044AVDDFRQ1', 'TSOT-23-8'): None,
    ('FTSH-105-01-L-DV-K', 'FTSH-105-01-L-DV-K'): None,
    ('MAX4995AAUT+T', 'SOT-23-6_Handsoldering'): None,
    ('TQP7M9106', 'QFN24_TQP7M9104_QOR'): None,
    ('MMCX-J-P-H-RA-TH1', 'COAX4_MMCX-J-P-H-RA-TH1_SAI'): None,
    ('CONUFL001-SMD-T', 'CONN1_CONUFL_TEC'): None,
    ('STWD100NYWY3F', 'SOT-23-5'): None,
    ('ESQ-126-39-G-D', 'CONN_ESQ-126-39-G-D_SAI'): None,
    ('TPS62A02AQDRLRQ1', 'DRL0006A-MFG'): None,
    ('O 16,0-JT22CT-A-P-3,3-LF', 'Oscillator_SMD_SiT_PQFN-4Pin_2.5x2.0mm'): None,
    ('TG2520SMN 16.0000M-MCGNNM3', 'Oscillator_SMD_SiT_PQFN-4Pin_2.5x2.0mm'): None,
    ('UCE4031035LK005000-16.0M', 'Oscillator_SMD_SiT_PQFN-4Pin_3.2x2.5mm'): None,

    ('ADL5501AKSZ-R7', 'KS-6_ADI'): None,
    ('SN74AHC1G08QDCKRQ1', 'DCK5'): None,
    ('SN74AHC1G09QDCKRQ1', 'DCK5'): None,
    ('SN74LVC1G08B-EP', 'SOT-23-5'): None,
    ('QPC8010QTR7', 'QFN50P200X200X60-13N-D'): None,
    ('G125-MH11005L1P', 'G125-MH11005L1P'): None,
    ('DMP3056LDM-7', 'SOT-26-6_DMP3056LDM_DIO'): None,
    ('DMP2160UWQ-7', 'SOT-323_SC-70'): None,
    ('MPQ5072GG-AEC1-Z', 'QFN-12_MP5073_MNP'): None,
    ('M0L1228QRGERQ1', 'VQFN24_4P1X4P1_TEX'): None,
    ('2N7002TQ-7-F', 'SOT-523'): None,
    ('TPS71533QDCKRQ1', 'SOT-353_SC-70-5'): None,
    ('ADS1015BQDGSRQ1', 'TSSOP-10_3x3mm_P0.5mm'): None,
    ('ESD601DPYRQ1', 'DPY0002A-MFG'): None,
    ('CY7C65215-32LTXI', 'PG-VQFN-32-803'): ('Infineon', 'CY7C65215A-32LTXI'),
    ('CX90B1-24P', 'CX90B1-24P_HIR'): None,
    ('TLV75901PDRVT', 'DRV6_1X1P6_TEX'): None,
    ('FDC6318P', 'TSOT-23-6'): None,
    ('DAC121S101QCMK', 'DDC0006A_L'): ('TI', 'DAC121S101QCMK/NOPB'),
    ('SCPS-4-62+', 'SCPS462'): ('Minicircuits', 'SCPS-4-62+ with space-rated expoxy'),
    ('TMUX2821', 'Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm'): ('TI', 'TMUX2821DSGR'),
    ('TMUX2819', 'Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm'): ('TI', 'TMUX2819DSGR'),
    ('REF3133AQDBZRQ1', 'SOT-23'): None,
    ('GSB1C4K11DSHR', 'AMPHENOL_GSB1C4K11DSHR'): None,
    ('LM73100RPWR', 'RPW0010A-MFG'): None,
    ('TPS22919DCK', 'SOT-363_SC-70-6'): ('TI', 'TPS22919DCKR'),
    ('TLV803EC29DCK', 'DCK0003A-IPC_A'): ('TI', 'TLV803EC29DCKR'),

    ('TPS259474ARPW', 'RPW0010A-MFG'): ('TI', 'TPS259474ARPWR'),
    ('TPS259474LRPW', 'RPW0010A-MFG'): ('TI', 'TPS259474LRPWR'),
    ('TPS259470LRPW', 'RPW0010A-MFG'): ('TI', 'TPS259470LRPWR'),
    ('REF3130AQDBZRQ1', 'SOT-23'): None,
    ('CLVC1G08BMDBVREP', 'SOT-23-5'): None,
    ('CLVC1GX04MDRLREP', 'DRL6'): None,
    ('SN74LV6T06PWREP', 'TSSOP14_PW_TEX'): None,
    ('LT3045IMSE-1-PBF', 'MSE_12_ADI'): ('Analog', 'LT3045IMSE-1#PBF')
}

used = {}

def xlat_value_to_partnum(s, footprint):
    pf = (s, footprint)
    v = None
    if use_space:
        if pf in value_to_partnum_xlats_1a:
            v = value_to_partnum_xlats_1a[pf]
            pass
        pass
    else:
        if pf in value_to_partnum_xlats_1:
            v = value_to_partnum_xlats_1[pf]
            pass
        pass
    if v is None:
        if pf in value_to_partnum_xlats_2:
            v = value_to_partnum_xlats_2[pf]
        else:
            if pf not in other_components:
                unknown_components.append("('" + s + "', '" + footprint + "'): ('', '')")
                v = ('', s)
            elif other_components[pf] is not None:
                v = other_components[pf]
            else:
                v = ('', s)
                pass
            pass
        pass
    if find_unused:
        used[pf] = True
        pass
    v = [v[0], v[1]]
    if value_in_comment:
        v[1] = v[1] + " " + s
        pass
    return v

if do_xls:
    # Output in Excel format
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active

    lineno = 1
    ws.cell(lineno, 1, 'Comment')
    ws.cell(lineno, 2, 'Designator')
    ws.cell(lineno, 3, 'Footprint')
    ws.cell(lineno, 4, 'Value')
    ws.cell(lineno, 5, 'Manufacturer')
    ws.cell(lineno, 6, 'Quantity')

    for (designator, footprint, quantity, value) in bom_rows:
        if value == "TestPoint":
            continue
        lineno += 1
        footprint = xlat_footprint(footprint).strip('"')
        (mfg, partnum) = xlat_value_to_partnum(value, footprint)
        ws.cell(lineno, 1, partnum)
        ws.cell(lineno, 2, designator)
        ws.cell(lineno, 3, footprint)
        ws.cell(lineno, 4, value)
        ws.cell(lineno, 5, mfg)
        ws.cell(lineno, 6, quantity)
        pass

    wb.save(outfn)
    pass
else:
    # Output in CSV format
    if outfn == "-":
        outfile = sys.stdout
    else:
        outfile = open(outfn, "w")
        pass
    ocf = csv.writer(outfile)
    ocf.writerow(('Comment', 'Designator', 'Footprint', 'Value',
                  'Manufacturer', 'Quantity'))
    for (designator, footprint, quantity, value) in bom_rows:
        if value == "TestPoint":
            continue
        footprint = xlat_footprint(footprint).strip('"')
        (mfg, partnum) = xlat_value_to_partnum(value, footprint)
        #comment = comment.replace('Ω', 'ohm')
        ocf.writerow((partnum, designator, footprint, value, mfg, quantity))
        pass
    pass

if unknown_components:
    print("Unknown components:", file=sys.stderr)
    for i in unknown_components:
        print("  " + i, file=sys.stderr)
        pass
    pass

if find_unused:
    print("Unused components:", file=sys.stderr)
    for i in value_to_partnum_xlats_1:
        if not i in used:
            print("  " + str(i), file=sys.stderr)
            pass
        pass
    for i in value_to_partnum_xlats_1a:
        if not i in used:
            print("  " + str(i), file=sys.stderr)
            pass
        pass
    for i in value_to_partnum_xlats_2:
        if not i in used:
            print("  " + str(i), file=sys.stderr)
            pass
        pass
    for i in other_components:
        if not i in used:
            print("  " + str(i), file=sys.stderr)
            pass
        pass
    pass

