BND     START   0
BACK    RESB    2045
        LDA     BACK
        LDA     FWD1
        RESB    2047
FWD1    RESW    1
        BASE    BPT
        LDA     BPT
        LDA     LAST
        RESB    3000
BPT     RESB    4095
LAST    RSUB
        NOBASE
        END