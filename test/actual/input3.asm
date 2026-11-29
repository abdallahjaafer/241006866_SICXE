BAD     START   0
BACK    RESB    2046
        LDA     BACK
        LDA     FAR
        RESB    2048
FAR     RSUB
        LDA     NOWHERE
        COMPR   A,Z
        +NORM
        LDA     #5000
        BYTE    X'F1A'
        END