# SIC/XE assembler entry point
import sys
from optab import OPTAB

def read_lines(path):
    with open(path) as f:
        return f.readlines()
lines = read_lines(sys.argv[1])

def parse_line(line):
    label = ""
    operation = ""
    operand = ""

    if line[0] == " ":
        words = line.split(None, 1)
        operation = words[0]
        operand = words[1] if len(words) > 1 else ""
    else:
        words = line.split(None, 2)
        label = words[0]
        operation = words[1]
        operand = words[2] if len(words) > 2 else ""

    return label, operation, operand

def instruction_size(operation):
    if operation.startswith("+"):
        return 4
    if operation in OPTAB:
        opcode, fmt = OPTAB[operation]
        return fmt
    return None

def constant_size(text):
    if text[0] == "C":
        return len(text) - 3
    if text[0] == "X":
        return (len(text) - 3) // 2
    return None

def directive_size(operation, operand):
    if operation == "RESW":
        return int(operand) * 3
    if operation == "RESB":
        return int(operand)
    if operation == "WORD":
        return 3
    if operation == "BYTE":
        return constant_size(operand)
    return None

def allocate_literals(pending, littab, locctr):
    for lit in pending:
        littab[lit] = locctr
        locctr += constant_size(lit[1:])
    pending.clear()
    return locctr

def pass1(lines):
    symtab = {}
    littab = {}
    pending = []
    records = []
    locctr = 0
    start = 0
    name = ""
    for line in lines:
        line = line.rstrip()
        if not line or line[0] == ".":
            continue
        label, operation, operand = parse_line(line)

        if operation == "START":
            name = label
            start = int(operand, 16)
            locctr = start
            records.append((locctr, label, operation, operand))
            continue

        records.append((locctr, label, operation, operand))

        if operation == "END":
            locctr = allocate_literals(pending, littab, locctr)
            break
        if operation == "LTORG":
            locctr = allocate_literals(pending, littab, locctr)
            continue

        if label:
            symtab[label] = locctr

        if operand.startswith("=") and operand not in littab and operand not in pending:
            pending.append(operand)

        size = instruction_size(operation)
        if size is None:
            size = directive_size(operation, operand)
        if size:
            locctr += size
    return symtab, littab, name, start, locctr - start, records

REGISTERS = {"A": 0, "X": 1, "L": 2, "B": 3, "S": 4, "T": 5, "F": 6, "PC": 8, "SW": 9}


def encode_format1(operation):
    return OPTAB[operation][0]


def encode_format2(operation, operand):
    opcode = OPTAB[operation][0]
    parts = operand.split(",")
    if operation in ("CLEAR", "TIXR"):
        first = REGISTERS[parts[0]]
        second = 0
    elif operation == "SVC":
        first = int(parts[0])
        second = 0
    elif operation in ("SHIFTL", "SHIFTR"):
        first = REGISTERS[parts[0]]
        second = int(parts[1]) - 1
    else:
        first = REGISTERS[parts[0]]
        second = REGISTERS[parts[1]]
    return opcode + f"{first:X}{second:X}"

def encode_format3(operation, operand, address, symtab, littab, base):
    opcode = int(OPTAB[operation][0], 16)
    n, i, x, b, p = 1, 1, 0, 0, 0
    text = operand

    if text.endswith(",X"):
        x = 1
        text = text[:-2]
    if text.startswith("#"):
        n, i = 0, 1
        text = text[1:]
    elif text.startswith("@"):
        n, i = 1, 0
        text = text[1:]

    if text == "":
        disp = 0
    elif text.isdigit():
        disp = int(text)
        if disp > 4095:
            raise ValueError(f"{operation} {operand}: number does not fit in 12 bits")
    else:
        if text.startswith("="):
            target = littab[text]
        else:
            target = symtab[text]
        disp = target - (address + 3)
        if -2048 <= disp <= 2047:
            p = 1
            disp = disp & 0xFFF
        elif base is not None and 0 <= target - base <= 4095:
            b = 1
            disp = target - base
        else:
            raise ValueError(f"{operation} {operand}: target out of PC range and no usable base")

    byte1 = opcode | (n << 1) | i
    flags = (x << 3) | (b << 2) | (p << 1)
    word = (byte1 << 16) | (flags << 12) | disp
    return f"{word:06X}"

def encode_format4(operation, operand, symtab, littab):
    name = operation[1:]
    if name not in OPTAB or OPTAB[name][1] != 3:
        raise ValueError(f"{operation}: only format 3 instructions can use +")
    opcode = int(OPTAB[name][0], 16)
    n, i, x = 1, 1, 0
    text = operand

    if text.endswith(",X"):
        x = 1
        text = text[:-2]
    if text.startswith("#"):
        n, i = 0, 1
        text = text[1:]
    elif text.startswith("@"):
        n, i = 1, 0
        text = text[1:]

    relocatable = False
    if text == "":
        addr = 0
    elif text.isdigit():
        addr = int(text)
        if addr > 0xFFFFF:
            raise ValueError(f"{operation} {operand}: number does not fit in 20 bits")
    else:
        addr = littab[text] if text.startswith("=") else symtab[text]
        relocatable = True

    byte1 = opcode | (n << 1) | i
    flags = (x << 3) | 1
    word = (byte1 << 24) | (flags << 20) | addr
    return f"{word:08X}", relocatable


def pass2(records, symtab, littab, start):
    base = None
    mods = []
    for address, label, operation, operand in records:
        if operation == "BASE":
            base = symtab[operand] if operand in symtab else int(operand)
            continue
        if operation == "NOBASE":
            base = None
            continue

        code = None
        if operation.startswith("+"):
            code, relocatable = encode_format4(operation, operand, symtab, littab)
            if relocatable:
                mods.append(f"M^{address + 1 - start:06X}^05")
        elif operation in OPTAB:
            fmt = OPTAB[operation][1]
            if fmt == 1:
                code = encode_format1(operation)
            elif fmt == 2:
                code = encode_format2(operation, operand)
            else:
                code = encode_format3(operation, operand, address, symtab, littab, base)

        if code is not None:
            print(f"{address:06X}  {operation:<8}{operand:<10}{code}")

    for m in mods:
        print(m)
    return mods

lines = read_lines(sys.argv[1])
symtab, littab, name, start, length, records = pass1(lines)
pass2(records, symtab, littab, start)


