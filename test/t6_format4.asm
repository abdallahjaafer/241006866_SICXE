F4      START   0
        +LDA    #5
        +JSUB   TARGET
        +LDA    TARGET,X
        +LDA    #TARGET
        +RSUB
TARGET  RSUB
        END