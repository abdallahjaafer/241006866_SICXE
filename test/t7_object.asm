OBJ     START   0
FIRST   LDA     LEN
        STA     BUF
        +JSUB   SUB1
        LDA     =C'EOF'
        J       FIRST
LEN     WORD    3
PTR     WORD    FIRST
MSG     BYTE    C'HELLO WORLD'
HEX     BYTE    X'F1A2'
BUF     RESB    10
SUB1    RSUB
        END     FIRST