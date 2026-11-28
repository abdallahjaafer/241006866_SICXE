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
            continue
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
    return symtab, littab, name, start, locctr - start


lines = read_lines(sys.argv[1])
symtab, littab, name, start, length = pass1(lines)
print(symtab)
print(littab)
print(name, f"{start:06X}", f"{length:06X}")
    


