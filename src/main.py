# SIC/XE assembler entry point
import sys
from optab import OPTAB

def read_lines(path):
    with open(path) as f:
        return f.readlines()
lines = read_lines(sys.argv[1])

def parse_line(line):
    words = line.split()
    label = ""
    operation = ""
    operand = ""

    if line[0] == " ":
        operation = words[0]
        operand = words[1] if len(words) > 1 else ""
    else:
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


for line in lines:
    line = line.rstrip()
    if not line:
        continue
    if line[0] == ".":
        continue
    label, operation, operand = parse_line(line)
    print(label, "|", operation, "|", operand)
    


