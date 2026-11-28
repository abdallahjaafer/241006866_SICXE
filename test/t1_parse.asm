. this is a comment line
FIRST   START   100

LOOP    LDA     #5
        RSUB
DONE    RSUB
        STA     DATA,X
DATA    RESW    1
        END     FIRST