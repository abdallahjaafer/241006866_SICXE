F3      START   0
FIRST   LDA     #5
        STA     VALUE
        LDA     VALUE,X
        LDA     @PTR
        LDA     #VALUE
        RSUB
PTR     WORD    0
VALUE   RESW    1
        END     FIRST