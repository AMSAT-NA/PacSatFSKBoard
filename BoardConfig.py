#!/usr/bin/python3

# Board configuration (assembly variant) handling for the PacSat FSK
# board.
#
# The board has many build options: board 0/1/2 for dual-board fault
# tolerance, shared or separate antennas, the diplexer, the
# directional coupler, off-board RF connections, and so on.  The
# rules for which parts are fitted for each option live here, and
# only here.  FixupBOM.py and FixupPOS.py use them to produce the BOM
# and position files for a given configuration, and the board
# configuration tables in docs/ICD.md are generated from them.
#
# Run as a program:
#
#   ./BoardConfig.py [options] -list
#       Print the parts fitted, removed, and changed in value relative
#       to the schematic for the given options.  Handy for reworking a
#       board.
#
#   ./BoardConfig.py -doc
#       Print the configuration tables in markdown.
#
#   ./BoardConfig.py -update-icd [docs/ICD.md]
#       Replace the generated tables in the ICD (between the
#       "BoardConfig" comment markers) with freshly generated ones.
#
#   ./BoardConfig.py -help
#       Print the options.
#
# With no configuration options, the schematic's DNP settings are
# used as-is.

import os
import re
import sys
import itertools

PCB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'PacSat_AFSK.kicad_pcb')
ICD_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'docs', 'ICD.md')

class ConfigError(Exception):
    pass

######################################################################
# Options
######################################################################

# Each option: (name, kind, default, help).  kind is 'flag', a tuple
# of allowed values, or 'list' (comma separated, may be repeated).
OPTION_DEFS = [
    ('board', ('0', '1', '2'), None,
     "Board number.  0 is a single board, 1 and 2 are the two boards"
     " in a dual-board fault tolerant configuration.  Giving this"
     " option turns on configuration processing; without it the"
     " schematic DNP settings are used as-is."),
    ('shared', 'flag', False,
     "Boards 1 and 2 share one set of antennas through the RF"
     " switches on board 1.  Without this each board has its own"
     " antennas."),
    ('antenna', ('separate', 'diplexer', 'both'), 'separate',
     "separate: separate TX and RX antennas on P15 and P17."
     "  diplexer: one dual band antenna on P25 through the diplexer."
     "  both: fit everything for both, except the diplexer's two 0 ohm"
     " resistors (R124, R138); the board comes up with separate"
     " antennas and adding those two resistors (and removing the"
     " antennas from P15/P17) switches it to the diplexer.  Ignored on"
     " board 2 with -shared, which gets its RF from board 1."),
    ('dual-hw', 'flag', False,
     "Board 0 only: fit the dual-board control hardware (U24 and its"
     " parts).  Always fitted on boards 1 and 2."),
    ('power-off', 'flag', False,
     "Board 0 only: fit the HW_POWER_OFF_N input circuit (U5 and its"
     " parts) instead of R221.  Use -fit R228 (or R229) to connect it"
     " to a PC104 pin.  Always fitted on boards 1 and 2."),
    ('board2-serial', 'flag', False,
     "Board 2 only: connect board 2's CPU serial port to the PC104"
     " on alternate pins (R208, R209)."),
    ('coupler', ('standard', 'forward', 'none'), 'standard',
     "standard: coupler measures forward and reverse power."
     "  forward: read forward power directly from the line, with an"
     " accurate 50 ohm termination on the coupler (better reverse"
     " power accuracy).  none: remove the power detectors and"
     " terminate the coupler."),
    ('tx-se', 'flag', False,
     "Fit the TX AX5043's single-ended output (ANTP1) and its class E"
     " network (L48, C155, L50, C202, L52, C204).  Its jumper to the"
     " PA is R240 and its off-board connector is P7.  If neither"
     " -tx-se nor -tx-diff is given, -tx-se is assumed.  C200 and C203"
     " are unvalued tuning spots for this network; use -fit and -value"
     " to fit them."),
    ('tx-diff', 'flag', False,
     "Fit the TX AX5043's differential output and its class E network"
     " and balun (L20-L25, C88-C92, the original circuit).  Its jumper"
     " to the PA is R102 and its off-board connector is P6."),
    ('pa-drive', ('se', 'diff'), None,
     "Which TX AX5043 output drives the PA, through its jumper: se"
     " (single-ended, R240) or diff (differential, R102).  This also"
     " fits that output's network.  If not given, the PA is driven by"
     " the single-ended output if it is fitted, otherwise by the"
     " differential output.  When both outputs are fitted, the one not"
     " driving the PA goes off board on its connector.  Firmware must"
     " select the output that drives the PA."),
    ('tx-offboard', 'flag', False,
     "Disconnect the on-board PA: remove the PA drive output's jumper"
     " (R240 or R102) and fit its connector (P7 or P6) instead, to take"
     " it off board.  With -tx-se -tx-diff both outputs go off board."
     "  Nothing then drives the PA, so the PA and everything after it"
     " to the transmit output are removed: the Power_Amp sheet, and"
     " R107, R98, P15 and the diplexer's TX arm (R124, L44, L49, C129)."
     "  With -shared the output parts are kept: on board 1 they carry"
     " board 2's transmitter, and on board 2 P15 is the cable to"
     " board 1."),
    ('keep-pa', 'flag', False,
     "With -tx-offboard, keep the PA and its output parts fitted."),
    ('backup-tx', 'flag', False,
     "Bring RX AX5043 4's single-ended TX output out on P23 for a"
     " backup transmitter, through its output network (remove R62)."
     "  C201 and C205 are unvalued tuning spots; use -fit and -value to"
     " fit them."),
    ('rx-in', ('lna', 'filter', 'splitter'), None,
     "Off-board receive input.  lna: into the LNA on P19."
     "  filter: into the filter after the LNA on P20."
     "  splitter: straight into the RF splitter on P8."),
    ('rx4-out', 'flag', False,
     "Route RX AX5043 4's receive input off board on P12 instead of"
     " from the splitter."),
    ('no-usb', 'flag', False,
     "Remove the whole USB section."),
    ('no-acp', 'flag', False,
     "Remove the whole antenna control processor (ACP) section."),
    ('no-leds', 'flag', False,
     "Remove all LEDs and their resistors (do this for flight boards)."),
    ('no-canA-term', 'flag', False,
     "Remove the terminator on CAN bus A"),
    ('no-canB-term', 'flag', False,
     "Remove the terminator on CAN bus B"),
    ('no-ax5043-1', 'flag', False,
     "Remove receive AX5043 1"),
    ('no-ax5043-2', 'flag', False,
     "Remove receive AX5043 2"),
    ('no-ax5043-3', 'flag', False,
     "Remove receive AX5043 3"),
    ('no-ax5043-4', 'flag', False,
     "Remove receive AX5043 4"),
    ('shields', 'flag', False,
     "Add the shields (S1-S9) to the board"),
    ('fit', 'list', None,
     "Fit these parts (comma separated reference designators),"
     " overriding everything else."),
    ('omit', 'list', None,
     "Do not fit these parts, overriding everything else."),
    ('value', 'list', None,
     "REF=VALUE: use VALUE for part REF.  Required for parts whose"
     " schematic value is a placeholder (\"0\")."),
]

OPTION_MAP = {o[0]: o for o in OPTION_DEFS}

class Config:
    """A board configuration.  The option values as given are in
    self.opt (keyed by option name, with "-" changed to "_").  Most
    options can also be read directly as attributes (c.shared,
    c.tx_offboard, ...); the properties below give the forms the rules
    use for the rest."""

    def __init__(self, **kw):
        opt = {}
        for (name, kind, default, h) in OPTION_DEFS:
            key = name.replace('-', '_')
            v = kw.pop(key, None)
            if v is None:
                v = default
                if kind == 'list':
                    v = []
            opt[key] = v
        if kw:
            raise ConfigError("Unknown config options: " + str(kw))
        self.opt = opt

    def __getattr__(self, name):
        # Only called for names that aren't properties or attributes.
        opt = self.__dict__.get('opt', {})
        if name in opt:
            return opt[name]
        raise AttributeError(name)

    def copy(self, **kw):
        d = dict(self.opt)
        d.update(kw)
        return Config(**d)

    @property
    def board(self):
        "The board number, as an integer."
        return int(self.opt['board'])

    @property
    def tx_se_used(self):
        "The TX AX5043's single-ended output network is fitted."
        return (self.opt['tx_se'] or self.opt['pa_drive'] == 'se'
                or not (self.opt['tx_diff']
                        or self.opt['pa_drive'] == 'diff'))

    @property
    def tx_diff_used(self):
        "The TX AX5043's differential output network is fitted."
        return self.opt['tx_diff'] or self.opt['pa_drive'] == 'diff'

    @property
    def pa_removed(self):
        "Nothing drives the PA, so it and its output parts come off."
        return self.opt['tx_offboard'] and not self.opt['keep_pa']

    @property
    def pa_source(self):
        "Which TX AX5043 output drives the PA: 'se' or 'diff'."
        if self.opt['pa_drive']:
            return self.opt['pa_drive']
        return 'se' if self.tx_se_used else 'diff'

    @property
    def share1_antenna(self):
        "Board 1 of a shared antenna pair (has the RF switches)."
        return self.board == 1 and self.shared

    @property
    def has_antenna(self):
        "This board has its own antenna connections."
        return not (self.board == 2 and self.shared)

    @property
    def antenna(self):
        """Antenna type.  Board 2 with shared antennas gets its RF from
        board 1, so it is always 'separate'."""
        if not self.has_antenna:
            return 'separate'
        return self.opt['antenna']

    @property
    def dir_coupler(self):
        "Directional coupler configuration."
        return self.opt['coupler']

    def describe(self):
        s = ['-board ' + self.opt['board']]
        for (name, kind, default, h) in OPTION_DEFS:
            if name == 'board':
                continue
            v = self.opt[name.replace('-', '_')]
            if kind == 'flag':
                if v:
                    s.append('-' + name)
            elif kind == 'list':
                for i in v:
                    s.append('-' + name + ' ' + i)
            elif v != default:
                s.append('-' + name + ' ' + v)
        return ' '.join(s)

def option_help():
    out = ["Board configuration options:"]
    for (name, kind, default, h) in OPTION_DEFS:
        if kind == 'flag':
            arg = ''
        elif kind == 'list':
            arg = ' <list>'
        else:
            arg = ' {' + '|'.join(kind) + '}'
        out.append("  -" + name + arg)
        words = h.split()
        line = "      "
        for w in words:
            if len(line) + len(w) > 72:
                out.append(line.rstrip())
                line = "      "
            line += w + " "
        out.append(line.rstrip())
    return '\n'.join(out)

def parse_args(argv):
    """Pull the configuration options out of argv.  Returns (config,
    remaining_args).  config is None if no -board option was given.
    Options may be given with one or two dashes."""
    vals = {}
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        name = a.lstrip('-')
        if a.startswith('-') and a != '--' and name in OPTION_MAP:
            kind = OPTION_MAP[name][1]
            key = name.replace('-', '_')
            if kind == 'flag':
                vals[key] = True
            else:
                if i + 1 >= len(argv):
                    raise ConfigError("Option -%s needs a value" % name)
                i += 1
                v = argv[i]
                if kind == 'list':
                    vals.setdefault(key, []).extend(
                        [x.strip() for x in v.split(',') if x.strip()])
                else:
                    if v not in kind:
                        raise ConfigError("Option -%s must be one of %s"
                                          % (name, ', '.join(kind)))
                    vals[key] = v
        else:
            rest.append(a)
        i += 1
    if 'board' not in vals:
        if vals:
            raise ConfigError("Configuration options given without -board")
        return (None, rest)
    return (Config(**vals), rest)

######################################################################
# Rules
######################################################################

# Each rule maps a reference designator to a function of the config
# returning True (fit), False (don't fit), or None (schematic
# default).  A rule may instead return a string, which means fit the
# part with that value.

BOARD1_JUMPERS = ['R157', 'R160', 'R193', 'R211',
                  'R224', 'R226', 'R228', 'R230']
BOARD2_JUMPERS = ['R192', 'R159', 'R223', 'R197',
                  'R227', 'R225', 'R231', 'R229']
# Pairs that must never both be fitted (they short PC104 lines
# together).
JUMPER_PAIRS = list(zip(BOARD1_JUMPERS, BOARD2_JUMPERS))

DUAL_HW_PARTS = ['U24', 'C198', 'R108', 'R101', 'R82', 'R103', 'R132',
                 'R104', 'R233', 'R92', 'R234', 'R53', 'R235',
                 'R185', 'R191']
POWER_OFF_PARTS = ['U5', 'R27', 'R117', 'R232', 'C197', 'R236']

RF_SWITCH_PARTS = ['R109', 'R128', 'C166', 'R105', 'R106',
                   'U34', 'C199', 'C141', 'R118', 'R133', 'C111',
                   'U31', 'C186', 'P26', 'U33', 'C185', 'P24']
RF_SWITCH_BYPASS = ['R96', 'R107']
ANT_BLEEDS = ['R97', 'R98']
ANT_CONNECTORS = ['P17', 'P15']
DIPLEXER_PARTS = ['C172', 'C112', 'L35', 'C129', 'L49', 'L44',
                  'R123', 'P25']
DIPLEXER_JUMPERS = ['R138', 'R124']

LED_PARTS = ['D2', 'R2', 'D3', 'R16', 'D4', 'R17', 'D5', 'R18']

CANA_TERM_PARTS = ['R50', 'R51', 'C48']
CANB_TERM_PARTS = ['R89', 'R90', 'C120']

def is_dual_board(c):
    return c.board in (1, 2)

RULES = {}

def rule(refs, f):
    for r in refs:
        if r in RULES:
            raise ConfigError("Duplicate rule for " + r)
        RULES[r] = f

# Board number and serial port
rule(['R93'], lambda c: c.board != 2)
rule(['R91'], lambda c: c.board == 2)
rule(['R206', 'R207'], lambda c: c.board != 2)
rule(['R208', 'R209'], lambda c: c.board == 2 and c.board2_serial)

# Dual-board PC104 line selection
rule(BOARD1_JUMPERS, lambda c: c.board == 1)
rule(BOARD2_JUMPERS, lambda c: c.board == 2)

# Dual-board control hardware and power off input
rule(DUAL_HW_PARTS, lambda c: is_dual_board(c) or c.dual_hw)
rule(POWER_OFF_PARTS, lambda c: is_dual_board(c) or c.power_off)
rule(['R221'], lambda c: not (is_dual_board(c) or c.power_off))

# Antenna switches and antenna configuration
rule(RF_SWITCH_PARTS, lambda c: c.share1_antenna)
rule(RF_SWITCH_BYPASS, lambda c: not c.share1_antenna)
rule(ANT_BLEEDS, lambda c: c.has_antenna and c.antenna != 'diplexer')
rule(ANT_CONNECTORS, lambda c: c.antenna != 'diplexer')
rule(DIPLEXER_PARTS, lambda c: c.antenna in ('diplexer', 'both'))
rule(DIPLEXER_JUMPERS, lambda c: c.antenna == 'diplexer')

# Directional coupler
rule(['U28', 'U29'], lambda c: c.dir_coupler != 'none')
rule(['R141'], lambda c: c.dir_coupler == 'standard')
rule(['R134'], lambda c: c.dir_coupler == 'forward')
rule(['R198'], lambda c: '50Ω' if c.dir_coupler == 'none' else None)
rule(['R199'], lambda c: '50Ω' if c.dir_coupler != 'standard' else None)

# TX AX5043 outputs.  Each output has its own network, drive net, PA
# jumper and off-board connector:
#   single-ended (ANTP1): TX_SE_PARTS -> RF-TX_OUT_DRV2 -> R240 / P7
#   differential:         TX_DIFF_PARTS -> RF-TX_OUT_DRV -> R102 / P6
# -tx-se and -tx-diff fit an output's network (single-ended if
# neither is given).  The output chosen by -pa-drive drives the PA
# through its jumper, or with -tx-offboard goes out its connector
# instead.  Any other fitted output goes out its connector.
TX_SE_JUMPER = 'R240'
TX_DIFF_JUMPER = 'R102'
TX_SE_CONN = 'P7'
TX_DIFF_CONN = 'P6'
TX_SE_PARTS = ['L48', 'C155', 'L50', 'C202', 'L52', 'C204']
TX_DIFF_PARTS = ['L20', 'L21', 'L22', 'L23', 'C88', 'C89', 'C90',
                 'C91', 'C92']
# DC path to ground on ANTP/ANTN, the differential output's 100nH
# chokes.  They are left off when only the single-ended output is
# used: ANTP1 has its own PA, so the differential PA is idle and
# ANTP/ANTN only go to the unfitted network.
TX_ANT_DC_FEED = ['L24', 'L25']
DIFF_ANT_DC_FEED_VALUE = '100nH'
SE_ANT_DC_FEED_VALUE = False

rule(TX_SE_PARTS, lambda c: c.tx_se_used)
rule(TX_DIFF_PARTS, lambda c: c.tx_diff_used)
rule(TX_ANT_DC_FEED,
     lambda c: DIFF_ANT_DC_FEED_VALUE if c.tx_diff_used
     else SE_ANT_DC_FEED_VALUE)
# ANTP1's 50 ohm termination, only when the single-ended output is
# not used.
rule(['R72'], lambda c: not c.tx_se_used)
rule([TX_SE_JUMPER],
     lambda c: c.pa_source == 'se' and not c.tx_offboard)
rule([TX_DIFF_JUMPER],
     lambda c: c.pa_source == 'diff' and not c.tx_offboard)
rule([TX_SE_CONN],
     lambda c: c.tx_se_used
     and (c.pa_source != 'se' or c.tx_offboard))
rule([TX_DIFF_CONN],
     lambda c: c.tx_diff_used
     and (c.pa_source != 'diff' or c.tx_offboard))

# Backup transmit.  The unvalued tuning spots (C200/C203, C201/C205)
# are left to -fit/-value.
BACKUP_TX_PARTS = ['L47', 'C154', 'L51', 'C207', 'L53', 'C206', 'P23']
rule(['R62'], lambda c: not c.backup_tx)
rule(BACKUP_TX_PARTS, lambda c: c.backup_tx)

# Shield parts
SHIELD_PARTS = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8', 'S9']
rule(SHIELD_PARTS, lambda c: c.shields)

# Off-board receive
rule(['P19'], lambda c: c.rx_in == 'lna')
rule(['C102', 'C103', 'L28'], lambda c: c.rx_in != 'lna')
rule(['P20'], lambda c: c.rx_in == 'filter')
rule(['R69'], lambda c: c.rx_in != 'filter')
rule(['P8'], lambda c: c.rx_in == 'splitter')
rule(['C132', 'L43', 'L42'], lambda c: c.rx_in != 'splitter')
rule(['P12'], lambda c: c.rx4_out)
rule(['C67'], lambda c: not c.rx4_out)

# LEDs
rule(LED_PARTS, lambda c: False if c.no_leds else None)

# CAN bus terminations
rule(CANA_TERM_PARTS, lambda c: False if c.no_canA_term else None)
rule(CANB_TERM_PARTS, lambda c: False if c.no_canB_term else None)

# The USB section is handled by sheet in resolve(), not by a rule.
USB_SHEET = ['usb.kicad_sch']

# The PA, and the transmit-only parts between it and the antenna.
# Removed when nothing drives the PA (-tx-offboard without -keep-pa).
# With -shared the output parts stay: on board 1 U33 routes board 2's
# transmitter through them, and on board 2 P15 is the cable to board 1.
PA_SHEET = ['Power_Amp.kicad_sch']
TX_OUTPUT_PARTS = ['R107', 'R98', 'P15', 'R124', 'L44', 'L49', 'C129']

# The ACP section is handled by sheet plus some extra parts.
ACP_SHEETS = ['antenna_control.kicad_sch', 'extraADC.kicad_sch']
ACP_PARTS = ['U62', 'R164', 'R216', 'R215', 'U61', 'R218', 'R217', 'C41']
rule(ACP_PARTS, lambda c: False if c.no_acp else None)

AX5043_1_SHEET = ['RX_1_ax5043.kicad_sch']
AX5043_2_SHEET = ['RX_2_ax5043.kicad_sch']
AX5043_3_SHEET = ['RX_3_ax5043.kicad_sch']
AX5043_4_SHEET = ['RX_4_ax5043.kicad_sch']

# Parts whose schematic value is only a placeholder.
PLACEHOLDER_VALUES = ('0', 'DNP')

######################################################################
# PCB reading
######################################################################

class Part:
    def __init__(self, ref, value, footprint, attrs, sheet):
        self.ref = ref
        self.value = value
        self.footprint = footprint   # Without the library name
        self.attrs = attrs
        self.sheet = sheet

    @property
    def dnp(self):
        return 'dnp' in self.attrs

    @property
    def smd(self):
        return 'smd' in self.attrs

    @property
    def in_bom(self):
        """Is this a real part that may go in the BOM?  KiCad marks
        DNP parts exclude_from_bom, so that only counts for non-DNP
        parts (fiducials, mounting holes and such)."""
        if 'board_only' in self.attrs:
            return False
        return self.dnp or 'exclude_from_bom' not in self.attrs

    @property
    def in_pos(self):
        return 'exclude_from_pos_files' not in self.attrs

def read_pcb(fn=None):
    if fn is None:
        fn = PCB_FILE
    s = open(fn, encoding='utf-8').read()
    parts = {}
    for m in re.finditer(r'\n\t\(footprint "([^"]+)"(.*?)\n\t\)(?=\n)',
                         s, re.S):
        body = m.group(2)
        ref = re.search(r'\(property "Reference" "([^"]*)"', body)
        val = re.search(r'\(property "Value" "([^"]*)"', body)
        if not ref or not val:
            continue
        attr = re.search(r'\n\t\t\(attr ([^)]*)\)', body)
        attrs = set(attr.group(1).split()) if attr else set()
        sheet = re.search(r'\(sheetfile "([^"]*)"\)', body)
        fp = m.group(1).split(':', 1)[-1]
        p = Part(ref.group(1), val.group(1), fp, attrs,
                 sheet.group(1) if sheet else '')
        if p.ref in parts:
            raise ConfigError("Duplicate reference %s in %s" % (p.ref, fn))
        parts[p.ref] = p
    if not parts:
        raise ConfigError("No footprints found in " + fn)
    return parts

######################################################################
# Resolving a configuration
######################################################################

def natural_key(ref):
    m = re.match(r'([A-Za-z_#]*)(\d*)(.*)', ref)
    return (m.group(1), int(m.group(2)) if m.group(2) else -1, m.group(3))

def _rules_only(c, parts=None):
    """Evaluate the rules (no -fit/-omit/-value, no USB) for c.
    Returns {ref: True/False/value string/None}."""
    return {ref: f(c) for ref, f in RULES.items()}

def resolve(c, parts, warn=None):
    """Work out the fitted parts and values for config c (or the
    schematic defaults if c is None).

    Returns {ref: value} for every fitted BOM part.  Raises
    ConfigError if the configuration is inconsistent."""
    if warn is None:
        warn = lambda s: sys.stderr.write("Warning: " + s + "\n")

    fit = {}
    value = {}
    for ref, p in parts.items():
        if p.in_bom:
            fit[ref] = not p.dnp
            value[ref] = p.value

    if c is None:
        return {r: value[r] for r in fit if fit[r]}

    errors = []

    for ref in RULES:
        if ref not in parts:
            errors.append("Rule for %s, which is not on the board"
                          " (renamed or removed?)" % ref)
    if c.keep_pa and not c.tx_offboard:
        warn("-keep-pa only matters with -tx-offboard")
    if c.board != 0 and c.dual_hw:
        warn("-dual-hw is always on for boards 1 and 2")
    if c.board != 0 and c.power_off:
        warn("-power-off is always on for boards 1 and 2")
    if c.board == 0 and c.shared:
        errors.append("-shared is only for boards 1 and 2")
    if c.board != 2 and c.board2_serial:
        errors.append("-board2-serial is only for board 2")
    if c.board == 2 and c.shared and c.opt['antenna'] != 'separate':
        warn("board 2 with -shared gets its RF from board 1;"
             " ignoring -antenna " + c.opt['antenna'])
    if errors:
        raise ConfigError('\n'.join(errors))

    for ref, f in RULES.items():
        r = f(c)
        if r is None:
            continue
        if isinstance(r, str):
            fit[ref] = True
            value[ref] = r
        else:
            fit[ref] = bool(r)

    if c.no_usb:
        for ref, p in parts.items():
            if p.sheet in USB_SHEET and ref in fit:
                fit[ref] = False

    if c.no_acp:
        for ref, p in parts.items():
            if p.sheet in ACP_SHEETS and ref in fit:
                fit[ref] = False

    if c.no_ax5043_1:
        for ref, p in parts.items():
            if p.sheet in AX5043_1_SHEET and ref in fit:
                fit[ref] = False

    if c.no_ax5043_2:
        for ref, p in parts.items():
            if p.sheet in AX5043_2_SHEET and ref in fit:
                fit[ref] = False

    if c.no_ax5043_3:
        for ref, p in parts.items():
            if p.sheet in AX5043_3_SHEET and ref in fit:
                fit[ref] = False

    if c.no_ax5043_4:
        for ref, p in parts.items():
            if p.sheet in AX5043_4_SHEET and ref in fit:
                fit[ref] = False

    if c.pa_removed:
        for ref, p in parts.items():
            if p.sheet in PA_SHEET and ref in fit:
                fit[ref] = False
        if c.has_antenna and not c.share1_antenna:
            for ref in TX_OUTPUT_PARTS:
                if ref in fit:
                    fit[ref] = False

    # User overrides
    for ref in c.fit + c.omit:
        if ref not in fit:
            errors.append("%s is not a part on the board" % ref)
    for ref in c.fit:
        if ref in fit:
            fit[ref] = True
    for ref in c.omit:
        if ref in fit:
            fit[ref] = False
    for v in c.value:
        if '=' not in v:
            errors.append("-value must be REF=VALUE, got " + v)
            continue
        (ref, val) = v.split('=', 1)
        ref = ref.strip()
        if ref not in fit:
            errors.append("%s is not a part on the board" % ref)
            continue
        value[ref] = val.strip()
        if not fit[ref]:
            warn("value given for %s, which is not fitted" % ref)

    # Consistency checks
    for (a, b) in JUMPER_PAIRS:
        if fit.get(a) and fit.get(b):
            errors.append("%s and %s are both fitted, which shorts"
                          " two PC104 lines together" % (a, b))
    if fit.get(TX_SE_JUMPER) and fit.get(TX_DIFF_JUMPER):
        errors.append("%s and %s are both fitted; both TX AX5043"
                      " outputs would drive the PA"
                      % (TX_SE_JUMPER, TX_DIFF_JUMPER))
    for (jumper, conn) in ((TX_SE_JUMPER, TX_SE_CONN),
                           (TX_DIFF_JUMPER, TX_DIFF_CONN)):
        if fit.get(jumper) and fit.get(conn):
            errors.append("%s and %s are both fitted; a TX AX5043"
                          " output can only go one place"
                          % (jumper, conn))
    if fit.get('R72') and fit.get('L48'):
        errors.append("R72 and the single-ended output network are"
                      " both fitted; R72 would load ANTP1")
    if fit.get('R221') and fit.get('U5'):
        errors.append("R221 and U5 are both fitted, which shorts U5's"
                      " output to WATCHDOG_OUT_N")
    if (fit.get('R124') or fit.get('R138')) and \
       (fit.get('P15') or fit.get('P17')):
        errors.append("The diplexer is connected (R124/R138) and the"
                      " separate antenna connectors (P15/P17) are"
                      " fitted; only one may be in use")
    if c.share1_antenna and not (fit.get('P24') and fit.get('P26')):
        errors.append("Board 1 with shared antennas needs P24 and P26"
                      " for the cables to board 2")
    if c.board == 2 and c.shared and not (fit.get('P15') and fit.get('P17')):
        errors.append("Board 2 with shared antennas needs P15 and P17"
                      " for the cables from board 1")
    rx_inputs = [r for r in ('P19', 'P20', 'P8') if fit.get(r)]
    if len(rx_inputs) > 1:
        errors.append("More than one off-board receive input fitted: "
                      + ', '.join(rx_inputs))
    for ref in sorted(fit, key=natural_key):
        if fit[ref] and value[ref] in PLACEHOLDER_VALUES:
            errors.append("%s is fitted but its value is a placeholder;"
                          " give -value %s=<value>" % (ref, ref))
    if errors:
        raise ConfigError('\n'.join(errors))

    return {r: value[r] for r in fit if fit[r]}

def changes(parts, fitted):
    """Return (added, removed, revalued) relative to the schematic."""
    added = []
    removed = []
    revalued = []
    for ref in sorted(parts, key=natural_key):
        p = parts[ref]
        if not p.in_bom:
            continue
        if ref in fitted and p.dnp:
            added.append(ref)
        elif ref not in fitted and not p.dnp:
            removed.append(ref)
        if ref in fitted and fitted[ref] != p.value:
            revalued.append((ref, p.value, fitted[ref]))
    return (added, removed, revalued)

######################################################################
# Documentation tables
######################################################################

# A column is (title, base options, vary), where vary is a list of
# (option, values) that the cell is evaluated over.  A cell is "x" if
# the part is fitted in every variation, blank if in none.  If it
# depends only on the board number it says which board, otherwise
# "o" (optional).  A cell that only shows when a part is fitted with
# a value different from the schematic shows the value.

def _cfg(**kw):
    return Config(**kw)

TABLES = [
    ('board-number',
     "Board number and serial port",
     ['R91', 'R93', 'R206', 'R207', 'R208', 'R209'],
     [('Board0', dict(board='0'), []),
      ('Board1', dict(board='1'), []),
      ('Board2', dict(board='2'), [('board2_serial', (False, True))])]),

    ('dual-board',
     "Dual-board fault tolerance",
     BOARD1_JUMPERS + BOARD2_JUMPERS + DUAL_HW_PARTS,
     [('Board0', dict(board='0'), [('dual_hw', (False, True)),
                                   ('_user_jumpers', (False, True))]),
      ('Board1', dict(board='1'), []),
      ('Board2', dict(board='2'), [])]),

    ('power-off',
     "Power off input",
     POWER_OFF_PARTS + ['R221'],
     [('Board0', dict(board='0'), [('power_off', (False, True))]),
      ('Board1', dict(board='1'), []),
      ('Board2', dict(board='2'), [])]),

    ('antenna-switch',
     "Antenna switches",
     RF_SWITCH_PARTS + RF_SWITCH_BYPASS + ANT_BLEEDS,
     [('Board0', dict(board='0'), []),
      ('Board1 AS', dict(board='1', shared=True), []),
      ('Board2 AS', dict(board='2', shared=True), []),
      ('Board1 DA', dict(board='1'), []),
      ('Board2 DA', dict(board='2'), [])]),

    ('diplexer',
     "Antenna type",
     DIPLEXER_JUMPERS + DIPLEXER_PARTS + ANT_CONNECTORS + ANT_BLEEDS,
     [('Separate AS', dict(shared=True, antenna='separate'),
       [('board', ('1', '2'))]),
      ('Diplexer AS', dict(shared=True, antenna='diplexer'),
       [('board', ('1', '2'))]),
      ('Both AS', dict(shared=True, antenna='both'),
       [('board', ('1', '2'))]),
      ('Separate DA/Board0', dict(antenna='separate'),
       [('board', ('0', '1', '2'))]),
      ('Diplexer DA/Board0', dict(antenna='diplexer'),
       [('board', ('0', '1', '2'))]),
      ('Both DA/Board0', dict(antenna='both'),
       [('board', ('0', '1', '2'))])]),

    ('coupler',
     "Directional coupler",
     ['U28', 'U29', 'R141', 'R134', 'R198', 'R199'],
     [('standard', dict(board='0'), []),
      ('forward', dict(board='0', coupler='forward'), []),
      ('none', dict(board='0', coupler='none'), [])]),

    ('offboard-tx',
     "Transmit output and off-board transmit",
     [TX_SE_JUMPER, TX_SE_CONN, 'R72'] + TX_SE_PARTS
     + [TX_DIFF_JUMPER, TX_DIFF_CONN] + TX_DIFF_PARTS + TX_ANT_DC_FEED
     + ['R62'] + BACKUP_TX_PARTS,
     [('default', dict(board='0'), []),
      ('-tx-offboard', dict(board='0', tx_offboard=True), []),
      ('-tx-diff', dict(board='0', tx_diff=True), []),
      ('-tx-diff -tx-offboard', dict(board='0', tx_diff=True,
                                     tx_offboard=True), []),
      ('-tx-se -tx-diff', dict(board='0', tx_se=True, tx_diff=True), []),
      ('-tx-se -tx-diff -pa-drive diff',
       dict(board='0', tx_se=True, tx_diff=True, pa_drive='diff'), []),
      ('-tx-se -tx-diff -tx-offboard',
       dict(board='0', tx_se=True, tx_diff=True, tx_offboard=True), []),
      ('-backup-tx', dict(board='0', backup_tx=True), [])]),

    ('offboard-rx',
     "Off-board receive",
     ['P19', 'C102', 'C103', 'L28', 'P20', 'R69', 'P8', 'C132', 'L43',
      'L42', 'P12', 'C67'],
     [('default', dict(board='0'), []),
      ('-rx-in lna', dict(board='0', rx_in='lna'), []),
      ('-rx-in filter', dict(board='0', rx_in='filter'), []),
      ('-rx-in splitter', dict(board='0', rx_in='splitter'), []),
      ('-rx4-out', dict(board='0', rx4_out=True), [])]),
]

def _cell(parts, ref, base, vary):
    """Evaluate one table cell."""
    dims = [d for d in vary if not d[0].startswith('_')]
    user_jumpers = any(d[0] == '_user_jumpers' for d in vary)
    results = []
    for combo in itertools.product(*[d[1] for d in dims]):
        kw = dict(base)
        kw.update({d[0]: v for (d, v) in zip(dims, combo)})
        c = _cfg(**kw)
        r = RULES[ref](c)
        if r is None:
            r = not parts[ref].dnp
        results.append((dict(zip([d[0] for d in dims], combo)), r))
    if user_jumpers and ref in BOARD1_JUMPERS + BOARD2_JUMPERS:
        return 'o'
    vals = [r for (_, r) in results]
    strs = [v for v in vals if isinstance(v, str)]
    fitted = [bool(v) for v in vals]
    if all(fitted):
        if strs and len(strs) == len(vals) and len(set(strs)) == 1:
            return strs[0]
        return 'x'
    if not any(fitted):
        return ''
    # Mixed: is it only by board number?
    boards = [d.get('board') for (d, v) in results if v]
    others = [d for d in dims if d[0] != 'board']
    if not others and boards:
        return ', '.join('board' + b for b in boards)
    return 'o'

def _md_table(header, rows):
    """Markdown table, padded so the columns line up in the source.
    The last column is only padded to its header width."""
    n = len(header)
    widths = [max([len(header[i]), 3] + [len(r[i]) for r in rows])
              for i in range(n - 1)]
    widths.append(max(len(header[-1]), 3))
    def line(cells, pad_last):
        out = []
        for i, cell in enumerate(cells):
            if i < n - 1 or pad_last:
                cell = cell.ljust(widths[i])
            out.append(' ' + cell + ' ')
        return '|' + '|'.join(out) + '|'
    s = [line(header, True), line(['---'] * n, True)]
    for r in rows:
        s.append(line(r, False))
    return '\n'.join(s)

def make_table(parts, key):
    for (k, title, refs, cols) in TABLES:
        if k == key:
            break
    else:
        raise ConfigError("Unknown table " + key)
    header = ['Device'] + [c[0] for c in cols]
    rows = []
    for ref in refs:
        rows.append([ref] + [_cell(parts, ref, base, vary)
                             for (_, base, vary) in cols])
    return _md_table(header, rows)

def all_tables(parts):
    out = []
    for (k, title, refs, cols) in TABLES:
        out.append("<!-- BEGIN BoardConfig %s -->" % k)
        out.append(make_table(parts, k))
        out.append("<!-- END BoardConfig %s -->" % k)
        out.append('')
    return '\n'.join(out)

def update_icd(parts, fn=None):
    if fn is None:
        fn = ICD_FILE
    s = open(fn, encoding='utf-8').read()
    found = []
    for (k, title, refs, cols) in TABLES:
        pat = re.compile(r'(<!-- BEGIN BoardConfig %s -->\n)(?:.*?\n)?'
                         r'(<!-- END BoardConfig %s -->)'
                         % (re.escape(k), re.escape(k)), re.S)
        if pat.search(s):
            found.append(k)
            table = make_table(parts, k)
            s = pat.sub(lambda m: m.group(1) + table + '\n' + m.group(2),
                        s)
    missing = [t[0] for t in TABLES if t[0] not in found]
    open(fn, 'w', encoding='utf-8').write(s)
    return (found, missing)

######################################################################
# Self check: every combination of the main options must resolve
######################################################################

def check_all(parts):
    n = 0
    bad = []
    quiet = lambda s: None
    for board in ('0', '1', '2'):
        for shared in ((False,) if board == '0' else (False, True)):
            for antenna in ('separate', 'diplexer', 'both'):
                if board == '2' and shared and antenna != 'separate':
                    continue
                for coupler in ('standard', 'forward', 'none'):
                    for (tx_se, tx_diff, tx_offboard, keep_pa,
                         pa_drive) in \
                        itertools.product((False, True), (False, True),
                                          (False, True), (False, True),
                                          (None, 'se', 'diff')):
                        if keep_pa and not tx_offboard:
                            continue
                        c = Config(board=board, shared=shared,
                                   antenna=antenna, coupler=coupler,
                                   tx_se=tx_se, tx_diff=tx_diff,
                                   tx_offboard=tx_offboard,
                                   keep_pa=keep_pa,
                                   pa_drive=pa_drive)
                        n += 1
                        try:
                            resolve(c, parts, quiet)
                        except ConfigError as e:
                            bad.append((c.describe(), str(e)))
    return (n, bad)

######################################################################
# Main
######################################################################

def main(argv):
    try:
        (c, rest) = parse_args(argv)
    except ConfigError as e:
        sys.stderr.write(str(e) + "\n")
        return 1
    pcb = None
    action = None
    icd = None
    i = 0
    while i < len(rest):
        a = rest[i]
        if a in ('-help', '--help', '-h'):
            print(option_help())
            return 0
        elif a == '-pcb':
            i += 1
            pcb = rest[i]
        elif a in ('-list', '-doc', '-check', '-update-icd'):
            action = a
            if a == '-update-icd' and i + 1 < len(rest) and \
               not rest[i + 1].startswith('-'):
                i += 1
                icd = rest[i]
        else:
            sys.stderr.write("Unknown argument: %s\n" % a)
            return 1
        i += 1
    try:
        parts = read_pcb(pcb)
        if action == '-doc':
            print(all_tables(parts))
        elif action == '-update-icd':
            (found, missing) = update_icd(parts, icd)
            print("Updated tables: " + ', '.join(found))
            if missing:
                print("Tables with no markers in the ICD: "
                      + ', '.join(missing))
        elif action == '-check':
            (n, bad) = check_all(parts)
            for (d, e) in bad:
                print(d + ":\n  " + e.replace('\n', '\n  '))
            print("%d configurations checked, %d failed" % (n, len(bad)))
            return 1 if bad else 0
        else:
            fitted = resolve(c, parts)
            (added, removed, revalued) = changes(parts, fitted)
            print("Configuration: " +
                  (c.describe() if c else "schematic defaults"))
            print("Fit (DNP in schematic): " + ' '.join(added))
            print("Remove (fitted in schematic): " + ' '.join(removed))
            for (ref, old, new) in revalued:
                print("Change value: %s %s -> %s" % (ref, old, new))
    except ConfigError as e:
        sys.stderr.write(str(e) + "\n")
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
