import json,glob,re,zipfile
MON={m:i+1 for i,m in enumerate('January February March April May June July August September October November December'.split())}
G=[('Savage (Texon)',r'TEXON|SAVAGE'),('Enterprise',r'^EN\w*PR\w*SE?\b|ENTER?P|ENTPER|ENTERPISE|^EPC\b|SHIN ?OAK|SHNOAK|SEMINOLE|LEVERET|^EPD'),
('Energy Transfer',r'L[OA]+N?E? ?-? ?(STAR|ATSR)|LONESTAR|LOANSTAR|LONE +STAR|ENERGY TRANSFER|^ETC\b|^ET\b|SUNOCO|^ETP'),
('EnLink',r'ENLINK'),('Phillips 66 / DCP',r'\bDCP|^DENGL|PH?ILL?I?PSS*66|PHILLPS|OHILLIPS|SAND ?S? HILL|PHILLIPS ?66|^P66|DUKE ENERGY|EPIC|SEABREEZE'),
('Targa',r'TARGA|GRAND PRIX'),('ONEOK',r'ONEOK|OKEOK|ONE OK|MEDALLION|MAGELLAN'),('BANGL',r'BANG[AL]'),('Kinder Morgan (Copano)',r'KINDER|COPA?N[AO]+|^KM'),
('BP',r'^BP|BBPNA'),('Plains',r'PLAINS'),('ConocoPhillips',r'CONOCO'),('MPLX / Marathon',r'MARATHON|MPLX|MARKWEST|NORTHWIND|N0RTHWIND'),
('Chevron Phillips',r'CHEVRON PH'),('Shell',r'SHELL'),('Axis',r'^AXIS'),('SCM Alpine',r'SCM'),('NuStar',r'NUSTAR'),('Chaparral',r'CHAPP?AR+AL'),('Coastal Bend',r'COASTAL BEND'),
('Concord',r'CONCORD'),('Rio Energy',r'^RIO ENERGY'),('Western Midstream',r'^WGR|WESTERN GAS|WESTERN MID'),
('Unnamed / various',r'^PIPELINE CO|VARIOUS|^N/|^NONE|^NGL|^LPG SALES|^MIX|^TRUCK|^PIPELINE$|^OTHER|^UNKNOWN|^MONT BELVIEU|^OMBS')]
def canon(n):
    n=re.sub(r'\s+',' ',(n or '').strip().upper())
    if not n: return 'Unnamed / various'
    for g,r in G:
        if re.search(r,n): return g
    return re.sub(r'[,.]? *(LLC|L\.L\.C\.?|LP|L\.P\.?|INC\.?|LTD\.?|CO\.?|COMPANY)$','',n).title()[:40]
def cls(c,o):
    o=(o or '').upper()
    if c!='Other': return {'Condensate':'Condensate','Scrubber Oil':'Condensate','Gasoline':'Natural gasoline'}.get(c,c)
    if re.search(r'^DRIP|CRUDE|DISTILL|^COND|SCRUB',o): return 'Condensate'
    if re.fullmatch(r'\s*(ISO|I|N|NORMAL)?[ -]*BUTANE\s*',o): return 'Butane'
    if re.fullmatch(r'\s*(NATURAL GASOLINE|PENTANES?)\s*',o): return 'Natural gasoline'
    if re.fullmatch(r'\s*E/?P ?MIX\s*',o): return 'Ethane'
    return 'Raw NGL mix'
f0=lambda v: float(re.sub(r'[^\d.\-]','',str(v)) or 0) if v not in(None,'') else 0.0
def load(d):
    """latest filing per plant and month, from the RRC monthly zips"""
    best={}
    for z in glob.glob(d+'/*.zip'):
        zf=zipfile.ZipFile(z)
        for n in zf.namelist():
            if not n.lower().endswith('.json'): continue
            j=json.loads(zf.read(n).decode('utf-8-sig','replace'),strict=False)
            for x in (j[list(j)[0]] if isinstance(j,dict) else j):
                m=f"{x['ReportingPeriodYear']}-{MON.get(x['ReportingPeriodMonth'],0):02d}"
                k=(x['Serial Number'].strip(),m)
                if k not in best or int(x['ReportR3Key'])>int(best[k]['ReportR3Key']): best[k]=x
    return best
