MAIN    START   0
FIRST   CLEAR   A
        COMPR   A,B
        NORM
        LDA     =C'EOF'
        STA     OUT
        +JSUB   SUB1
        LTORG
MSG     BYTE    C'HI'
VAL     WORD    7
PTR     WORD    FIRST
OUT     RESW    1
SUB1    RSUB
        END     FIRST