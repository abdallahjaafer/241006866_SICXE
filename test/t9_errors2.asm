ERR2    START   0
        LDA     NOWHERE
        COMPR   A,Z
        +NORM
        SHIFTL  A,17
        LDA     #5000
        BYTE    X'F1A'
        END