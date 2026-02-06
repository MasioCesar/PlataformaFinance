# Lista Atualizada de Ações da B3 (Ações e Units)

B3_TICKERS = [
    # Setor Financeiro / Bancos / Seguros
    "ABCB4", "ADMF3", "B3SA3", "BAZA3", "BBAS3", "BBDC3", "BBDC4", "BBSE3", 
    "BEES3", "BEES4", "BGIP3", "BGIP4", "BMEB3", "BMEB4", "BMGB4", "BMIN4", 
    "BNBR3", "BPAC11", "BPAC3", "BPAC5", "BPAN4", "BRBI11", "BRSR3", "BRSR5", 
    "BRSR6", "BSLI3", "BSLI4", "CXSE3", "IGTI11", "IGTI3", "IGTI4", "IRBR3", 
    "ITSA3", "ITSA4", "ITUB3", "ITUB4", "PINE11", "PINE3", "PINE4", "PSSA3", 
    "SANB11", "SANB3", "SANB4", "WIZC3", "BMOB3",

    # Energia / Saneamento / Utilidade Pública
    "AFLT3", "ALUP11", "ALUP3", "ALUP4", "AURE3", "BRAV3", "CEEB3", "CEEB5", 
    "CEGR3", "CGAS3", "CGAS5", "CMIG3", "CMIG4", "CPFE3", "CPLE3", "CSAN3", 
    "CSMG3", "EGIE3", "EKTR4", "ENEV3", "ENGI11", "ENGI3", "ENGI4", "ENMT3", 
    "ENMT4", "EQPA3", "EQPA5", "EQPA7", "EQTL3", "GEPA3", "GEPA4", "LIGT3", 
    "NEOE3", "PETR3", "PETR4", "PRIO3", "RAIZ4", "RECV3", "REDE3", "RNEW3", 
    "RNEW4", "SAPR11", "SAPR3", "SAPR4", "SBSP3", "TAEE11", "TAEE3", "TAEE4", 
    "TIMS3", "UGPA3", "VBBR3", "VIVT3",

    # Materiais Básicos / Mineração / Siderurgia / Papel
    "BRAP3", "BRAP4", "BRKM3", "BRKM5", "BRKM6", "CBAV3", "CMIN3", "CRPG3", 
    "CRPG5", "CRPG6", "CSNA3", "DXCO3", "EUCA3", "EUCA4", "FESA3", "FESA4", 
    "GGBR3", "GGBR4", "GOAU3", "GOAU4", "KLBN11", "KLBN3", "KLBN4", "LUXM4", 
    "PTBL3", "RANI3", "SUZB3", "UNIP3", "UNIP5", "UNIP6", "USIM3", "USIM5", 
    "VALE3", "ETER3", "SEQL3",

    # Varejo / Consumo / Comércio / Saúde
    "AALR3", "ABEV3", "ALOS3", "ALPA3", "ALPA4", "AMAR3", "AMBP3", "AMER3", 
    "ASAI3", "AZTE3", "AZZA3", "BEEF3", "BHIA3", "BLAU3", "CAML3", "CEAB3", 
    "COGN3", "CVCB3", "DASA3", "DEXP3", "DEXP4", "DOTZ3", "ESPA3", "FLRY3", 
    "GMAT3", "GRND3", "GUAR3", "HAPV3", "HBRE3", "HYPE3", "LREN3", "MATD3", 
    "MDIA3", "MEAL3", "MGLU3", "MRVE3", "MULT3", "MYPK3", "ODPV3", "ONCO3", 
    "PCAR3", "PFRM3", "PGMN3", "PNVL3", "QUAL3", "RADL3", "RDOR3", "SBFG3", 
    "SLCE3", "SMFT3", "SMTO3", "TFCO4", "VIVA3", "VULC3", "VVEO3", "YDUQ3",

    # Construção / Imobiliário / Logística
    "ALLD3", "BIOM3", "CURY3", "CYRE3", "CYRE4", "DIRR3", "ECOR3", "EVEN3", 
    "EZTC3", "GFSA3", "HBOR3", "HBSA3", "JHSF3", "LAVV3", "LOGG3", "LOGN3", 
    "MELK3", "MRVE3", "MTRE3", "PDGR3", "PLPL3", "SYNE3", "TCSA3", "TEND3", 
    "TRIS3", "VIVR3",

    # Outros / Bens Industriais / Tecnologia
    "AERI3", "AGRO3", "AGXY3", "AHEB3", "ALPK3", "AMOB3", "ANIM3", "ARML3", 
    "ARND3", "ATED3", "AUAU3", "AVLL3", "AXIA3", "AXIA6", "AZEV11", "AZEV3", 
    "AZEV4", "BALM3", "BALM4", "BAUH4", "BDLL3", "BDLL4", "BIED3", "BIOM11", 
    "BMKS3", "BOBR4", "BPAN4", "BRST3", "CALI3", "CAMB3", "CASH3", "CBEE3", 
    "CEBR3", "CEBR5", "CEBR6", "CEDO4", "CEED3", "CLSC3", "CLSC4", "COCE5", 
    "CSED3", "CTAX3", "CTKA4", "CTSA3", "CTSA4", "DESK3", "DMVF3", "DOHL4", 
    "DTCY3", "EALT3", "EALT4", "EMAE4", "EMBJ3", "ENJU3", "EPAR3", "EQMA3B", 
    "ESTR4", "FICT3", "FIEI3", "FRIO3", "GPAR3", "GSHP3", "HAGA3", "HAGA4", 
    "HBTS5", "HETA4", "HOOT4", "IFCM3", "INTB3", "JALL3", "JFEN3", "JSLG3", 
    "KEPL3", "LAND3", "LAVV3", "LEVE3", "LJQQ3", "LPSB3", "LUPA3", "LWSA3", 
    "MAPT4", "MBRF3", "MDNE3", "MERC4", "MGEL4", "MILS3", "MLAS3", "MNDL3", 
    "MNPR3", "MOAR3", "MOTV3", "MOVI3", "MRSA3B", "MRSA5B", "MRSA6B", "MTSA4", 
    "MWET3", "MWET4", "NATU3", "NEXP3", "NGRD3", "NORD3", "NUTR3", "OBTC3", 
    "OFSA3", "OIBR3", "OIBR4", "OPCT3", "ORVR3", "OSXB3", "PATI3", "PATI4", 
    "PDTC3", "PEAB3", "PEAB4", "PLAS3", "PMAM3", "POMO3", "POMO4", "POSI3", 
    "PPLA11", "PRNR3", "PSVM11", "PTNT3", "PTNT4", "RADL3", "RAIL3", "RAPT3", 
    "RAPT4", "RCSL3", "RCSL4", "RENT3", "RENT4", "ROMI3", "RPAD3", "RPAD5", 
    "RPMG3", "RSID3", "RSUL4", "RVEE3", "SCAR3", "SEER3", "SHOW3", "SHUL4", 
    "SIMH3", "SNSY5", "SOJA3", "SOND5", "SOND6", "TASA3", "TASA4", "TECN3", 
    "TELB3", "TELB4", "TGMA3", "TKNO4", "TOKY3", "TOTS3", "TPIS3", "TRAD3", 
    "TTEN3", "TUPY3", "UCAS3", "VAMO3", "VITT3", "VLID3", "VSTE3", "VTRU3", 
    "WEGE3", "WEST3", "WDCN3", "WHRL3", "WHRL4", "WLMM3", "WLMM4"
]

# Garantir lista limpa e ordenada
B3_TICKERS = sorted(list(set(B3_TICKERS)))