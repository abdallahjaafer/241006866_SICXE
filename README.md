-- 241006866_SICXE
system programming assembler project 
SIC/XE assembler

student: abdallah mohamed abdallah jaafer , id:241006866

language: Python 3.14.6

* How to run:

- Requirements:
- Python 3.14.6
- No extra libraries. The assembler uses only Python's standard library.

* Command:
Open a terminal in the main project folder (`241006866_SICXE`) and run:

    python src/main.py <input_file> [output_file]

- `<input_file>` is the assembly source file to read.
- `[output_file]` is optional. If given, the object program is saved to that file.

* Example:

    python src/main.py test/actual/input1.asm test/actual/output1.obj

This reads `input1.asm`, prints the H, T, M and E records in the terminal,
and saves them in `output1.obj`.

* What happens;
- If the assembly succeeds, the object records are printed and the output file is written.
- If the source has errors, the program prints "Assembly FAILED" followed by each
  error with its line number and cause. No output file is written, and the program
  exits with code 1.
- If the input file can't be opened, the program prints a message saying so.

* How it works:

The assembler reads the source file twice. Pass 1 works out where everything
goes, and Pass 2 produces the machine code.

* Parsing:
Each line is split into label, operation and operand. A line that starts with a
space has no label, a line that starts with `.` is a comment, and blank lines are
skipped. Everything after the operation stays together as the operand, so
constants such as `C'HELLO WORLD'` are not cut at the spaces.

* Pass 1:
- A location counter (LOCCTR) keeps the address of the current line. It starts at
  the address given by `START` (0 if there is none).
- Each label is saved in the symbol table (SYMTAB) with the current LOCCTR value,
  before the size of that line is added.
- The size of each line comes from the opcode table (OPTAB) for instructions
  (1, 2 or 3 bytes, or 4 with a `+`), or from a rule for directives:
  `RESW n` is 3n bytes, `RESB n` is n, `WORD` is 3, and `BYTE` depends on the constant.
- Literals such as `=C'EOF'` are collected in a pending list and given addresses
  in the literal table (LITTAB) at `LTORG` and at `END`. Identical literals are
  stored once.
- The program length is the final LOCCTR minus the start address.
- Pass 1 also keeps every line with its address for Pass 2.

* Pass 2:
- Format 1 and 2 instructions are built from the opcode and register codes.
- Format 3 instructions set the n, i, x, b, p, e flags. For a symbol, PC-relative
  addressing is tried first (displacement from -2048 to 2047). If that does not fit,
  base-relative addressing is tried (0 to 4095) using the value set by `BASE`.
  If neither fits, an error is reported.
- Format 4 (`+`) uses a 20-bit address with e=1 and b=p=0.
- `BYTE`, `WORD` and the literal pool bytes are encoded as data.

* Object file:
- H record: program name, start address and length.
- T records: up to 30 bytes each. A new T record starts when the next bytes would
  go over 30, or when there is a gap in addresses (for example after `RESB`).
- M records: only for fields that hold a symbol's address (format 4 symbols and
  `WORD` with a symbol), so the loader can relocate them.
- E record: the address where execution starts.

* Errors:
Errors are collected with their line number and cause. If there is any error, the
program prints "Assembly FAILED", lists the errors, writes no object file, and
exits with code 1.

* Files:

- `src/main.py` : the assembler (parser, both passes, object file writer, errors)
- `src/optab.py` : the opcode table (OPTAB)
- `test/` : small tests I wrote during development
- `test/actual/` : the final test inputs, their outputs, and a table of which case each one covers
- `screenshot/` : four screenshots of terminal runs
- `CHECKLIST.md` : my feature checklist, each feature linked to a test file
- `SUBMISSION_CHECKLIST.md` : the departmental submission checklist

* Test evidence:

* Development tests (`test/`):
| `t1_example.asm` | The example from the project guide, with its expected object file |
| `t1_parse.asm` | Parsing: comments, blank lines, no-label lines, `DATA,X` operands |
| `t2_pass1.asm` | LOCCTR, SYMTAB, `BYTE`, `RESB`, `WORD` |
| `t3_literals.asm` | Literals, repeated literals, `LTORG` |
| `t4_formats12.asm` | Format 1 and 2 instructions |
| `t5_format3.asm` | Format 3 flags and PC-relative addressing |
| `t6_format4.asm` | Format 4 and M records |

* Final tests (`test/actual/`):
| `input1.asm` | `output1.obj` | Successful assembly: formats 1-4, literal, `LTORG`, `BYTE`, `WORD`, M records |
| `input2.asm` | `output2.obj` | Boundaries: PC-relative -2048 and +2047, base-relative 0 and 4095 |
| `input3.asm` | `output3.txt` | Invalid input found in Pass 2 (7 errors) |
| `input4.asm` | `output4.txt` | Invalid input found in Pass 1 (3 errors) |

* Screenshots:
- [Run 1](screenshot/run1.png)
- [Run 2](screenshot/run2.png)
- [Run 3](screenshot/run3.png)
- [Run 4](screenshot/run4.png)