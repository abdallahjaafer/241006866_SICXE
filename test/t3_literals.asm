LIT     START   0
        LDA     =C'EOF'
        LDX     =X'05'
        LDA     =C'EOF'
        LTORG
        LDB     =X'05'
        STA     OUT
OUT     RESW    1
        END