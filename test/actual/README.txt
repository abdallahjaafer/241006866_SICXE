FINAL TESTS: 
Input        Expected output     Result
input1.asm   output1.obj         Successful assembly
input2.asm   output2.obj         Successful assembly (boundary cases)
input3.asm   output3.txt         Assembly FAILED, 7 errors (found in Pass 2)
input4.asm   output4.txt         Assembly FAILED, 3 errors (found in Pass 1)


Format 1 (NORM), format 2 (CLEAR, COMPR)            input1
Format 3 (LDA, STA, RSUB)                           input1
Format 4 (+JSUB) and its M record                   input1
Literal =C'EOF' and LTORG                           input1
BYTE, WORD, RESW                                    input1
WORD holding a symbol (M record, length 06)         input1
RESB                                                input2
PC-relative displacement -2048 and +2047            input2
PC-relative displacement out of range (-2049)       input3, line 3
PC-relative out of range, no base (+2048)           input3, line 4
Undefined symbol                                    input3, line 7
Unknown register                                    input3, line 8
+ on a format 1 instruction (+NORM)                 input3, line 9
Number too big for 12 bits (#5000)                  input3, line 10
BYTE hex constant with an odd number of digits      input3, line 11
Unknown operation                                   input4, line 5
Duplicate label                                     input4, line 8
Bad RESW count                                      input4, line 9
No object file written when assembly fails          input3, input4
