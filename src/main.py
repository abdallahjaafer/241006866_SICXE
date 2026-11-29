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

    if line[0] in (" ", "\t"):
        words = line.split(None, 1)
        operation = words[0]
        operand = words[1] if len(words) > 1 else ""
    else:
        words = line.split(None, 2)
        if len(words) < 2:
            raise ValueError(f"label '{words[0]}' has no operation")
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
    if operation in ("RESW", "RESB"):
        if not operand.isdigit():
            raise ValueError(f"{operation} needs a decimal count, got '{operand}'")
        count = int(operand)
        return count * 3 if operation == "RESW" else count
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

def pass1(lines, errors):
    symtab = {}
    littab = {}
    pending = []
    records = []
    locctr = 0
    start = 0
    name = ""
    found_end = False
    lineno = 0
    for lineno, line in enumerate(lines, start=1):
        line = line.rstrip()
        if not line or line[0] == ".":
            continue
        try:
            label, operation, operand = parse_line(line)

            if operation == "START":
                name = label
                try:
                    start = int(operand, 16)
                except ValueError:
                    raise ValueError(f"bad START address '{operand}'")
                if start > 0xFFFFF:
                    raise ValueError("START address is above FFFFF")
                locctr = start
                records.append((lineno, locctr, label, operation, operand))
                continue

            records.append((lineno, locctr, label, operation, operand))

            if operation == "END":
                locctr = allocate_literals(pending, littab, locctr)
                found_end = True
                break
            if operation == "LTORG":
                locctr = allocate_literals(pending, littab, locctr)
                continue

            if label:
                if label in symtab:
                    raise ValueError(f"duplicate label '{label}'")
                symtab[label] = locctr

            if operand.startswith("=") and operand not in littab and operand not in pending:
                constant_bytes(operand[1:])
                pending.append(operand)

            size = instruction_size(operation)
            if size is None:
                size = directive_size(operation, operand)
            if size is None and operation not in ("BASE", "NOBASE"):
                raise ValueError(f"unknown operation '{operation}'")
            if size:
                if locctr + size > 0x100000:
                    raise ValueError("address goes past FFFFF")
                locctr += size
        except ValueError as e:
            errors.append((lineno, str(e)))
        except IndexError:
            errors.append((lineno, "missing or malformed operand"))

    if not found_end:
        errors.append((lineno, "missing END directive"))
    return symtab, littab, name, start, locctr - start, records

REGISTERS = {"A": 0, "X": 1, "L": 2, "B": 3, "S": 4, "T": 5, "F": 6, "PC": 8, "SW": 9}


def encode_format1(operation):
    return OPTAB[operation][0]


def register(name):
    if name not in REGISTERS:
        raise ValueError(f"unknown register '{name}'")
    return REGISTERS[name]


def encode_format2(operation, operand):
    opcode = OPTAB[operation][0]
    parts = operand.split(",")
    if operation in ("CLEAR", "TIXR"):
        if len(parts) != 1:
            raise ValueError(f"{operation} takes one register")
        first = register(parts[0])
        second = 0
    elif operation == "SVC":
        if len(parts) != 1 or not parts[0].isdigit():
            raise ValueError("SVC needs one number")
        first = int(parts[0])
        if first > 15:
            raise ValueError("SVC number must be 0 to 15")
        second = 0
    elif operation in ("SHIFTL", "SHIFTR"):
        if len(parts) != 2 or not parts[1].isdigit():
            raise ValueError(f"{operation} needs a register and a count")
        first = register(parts[0])
        count = int(parts[1])
        if count < 1 or count > 16:
            raise ValueError(f"{operation} count must be 1 to 16")
        second = count - 1
    else:
        if len(parts) != 2:
            raise ValueError(f"{operation} takes two registers")
        first = register(parts[0])
        second = register(parts[1])
    return opcode + f"{first:X}{second:X}"

def encode_format3(operation, operand, address, symtab, littab, base):
    opcode = int(OPTAB[operation][0], 16)
    n, i, x, b, p = 1, 1, 0, 0, 0
    text = operand
    if (operation == "RSUB") != (operand == ""):
        raise ValueError(f"{operation}: only RSUB takes no operand")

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
    if (name == "RSUB") != (operand == ""):                              # NEW
        raise ValueError(f"{operation}: only RSUB takes no operand")     # NEW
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

def constant_bytes(text):
    if len(text) < 3 or text[1] != "'" or text[-1] != "'":
        raise ValueError(f"bad constant {text}")
    kind = text[0]
    body = text[2:-1]
    if body == "":
        raise ValueError(f"empty constant {text}")
    if kind == "C":
        return "".join(f"{ord(ch):02X}" for ch in body)
    if kind == "X":
        if len(body) % 2 != 0:
            raise ValueError(f"{text} needs an even number of hex digits")
        if not all(ch in "0123456789ABCDEFabcdef" for ch in body):
            raise ValueError(f"{text} has a non-hex digit")
        return body.upper()
    raise ValueError(f"bad constant {text}")


def encode_word(operand, symtab):
    if operand.isdigit() or (operand.startswith("-") and operand[1:].isdigit()):
        value = int(operand)
        if value < -8388608 or value > 16777215:
            raise ValueError(f"WORD {operand} does not fit in 3 bytes")
        return f"{value & 0xFFFFFF:06X}", False
    if operand in symtab:
        return f"{symtab[operand]:06X}", True
    raise ValueError(f"WORD {operand}: not a number or known symbol")


def entry_address(records, symtab, start):
    for lineno, address, label, operation, operand in records:
        if operation == "END" and operand:
            return symtab[operand]
    for lineno, address, label, operation, operand in records:
        if operation in OPTAB or operation.startswith("+"):
            return address
    return start


def build_object(name, start, length, chunks, mods, entry):
    out = [f"H^{name:<6}^{start:06X}^{length:06X}"]

    pieces = []
    for address, code in chunks:
        while len(code) > 60:
            pieces.append((address, code[:60]))
            address += 30
            code = code[60:]
        pieces.append((address, code))

    rec_start = None
    rec_codes = []
    rec_bytes = 0
    for address, code in pieces:
        size = len(code) // 2
        if rec_start is not None:
            gap = address != rec_start + rec_bytes
            too_big = rec_bytes + size > 30
            if gap or too_big:
                out.append(f"T^{rec_start:06X}^{rec_bytes:02X}^" + "^".join(rec_codes))
                rec_start = None
        if rec_start is None:
            rec_start = address
            rec_codes = []
            rec_bytes = 0
        rec_codes.append(code)
        rec_bytes += size
    if rec_start is not None:
        out.append(f"T^{rec_start:06X}^{rec_bytes:02X}^" + "^".join(rec_codes))

    out.extend(mods)
    out.append(f"E^{entry:06X}")
    return out


def pass2(records, symtab, littab, start, errors):
    base = None
    chunks = []
    mods = []
    for lineno, address, label, operation, operand in records:
        try:
            if operation == "BASE":
                if operand in symtab:
                    base = symtab[operand]
                elif operand.isdigit():
                    base = int(operand)
                else:
                    raise ValueError(f"BASE {operand}: unknown symbol")
                continue
            if operation == "NOBASE":
                base = None
                continue
            if operation == "END":
                if operand and operand not in symtab:
                    raise ValueError(f"END {operand}: unknown symbol")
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
            elif operation == "BYTE":
                code = constant_bytes(operand)
            elif operation == "WORD":
                code, relocatable = encode_word(operand, symtab)
                if relocatable:
                    mods.append(f"M^{address - start:06X}^06")

            if code is not None:
                chunks.append((address, code))
        except ValueError as e:
            errors.append((lineno, str(e)))
        except KeyError as e:
            errors.append((lineno, f"undefined symbol or register {e}"))
        except IndexError:
            errors.append((lineno, f"missing or malformed operand '{operand}'"))

    for lit, addr in littab.items():
        chunks.append((addr, constant_bytes(lit[1:])))
    chunks.sort(key=lambda chunk: chunk[0])
    return chunks, mods

if len(sys.argv) < 2:
    print("usage: python src/main.py <input.asm> [output.obj]")
    sys.exit(1)

try:
    lines = read_lines(sys.argv[1])
except FileNotFoundError:
    print(f"cannot open '{sys.argv[1]}'")
    sys.exit(1)

errors = []
symtab, littab, name, start, length, records = pass1(lines, errors)
if not errors:
    chunks, mods = pass2(records, symtab, littab, start, errors)

if errors:
    print(f"Assembly FAILED: {len(errors)} error(s)")
    for lineno, message in errors:
        print(f"  line {lineno}: {message}")
    sys.exit(1)

entry = entry_address(records, symtab, start)
object_lines = build_object(name, start, length, chunks, mods, entry)

for text in object_lines:
    print(text)

if len(sys.argv) > 2:
    with open(sys.argv[2], "w") as f:
        f.write("\n".join(object_lines) + "\n")

