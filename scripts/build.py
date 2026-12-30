"""Rebuild index.html from the files in data/.  Run:  python3 scripts/build.py"""
import json,glob,os,sys,datetime,collections
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
sys.dont_write_bytecode=True
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0]=[R+'/scripts',R+'/data/refinery']
import plants
from r1_may2025 import P1,BUY
NGL={251:'Propane',252:'Normal butane',253:'Isobutane',220:'Natural gasoline',632:'Propylene',633:'Butylene',634:'Butylene'}
PORT={101:(43.66,-70.26),103:(44.91,-66.99),104:(45.63,-70.26),105:(45.56,-67.43),106:(46.13,-67.84),108:(47.16,-67.93),109:(47.36,-68.33),115:(45.18,-67.28),131:(43.07,-70.76),152:(44.46,-68.92),201:(44.81,-73.08),203:(45.0,-72.67),206:(45.01,-71.51),207:(44.48,-73.21),209:(45.0,-72.1),211:(45.01,-71.79),212:(45.0,-73.09),401:(42.36,-71.05),402:(42.1,-72.59),408:(42.52,-70.9),502:(41.82,-71.41),701:(44.69,-75.49),704:(44.93,-74.89),705:(44.99,-74.5),708:(44.34,-75.92),712:(44.99,-73.45),715:(44.99,-74.31),901:(42.95,-78.9),1001:(40.7,-74.0),1002:(42.65,-73.75),1003:(40.73,-74.17),1101:(39.95,-75.16),1103:(39.74,-75.55),1105:(39.83,-75.25),1512:(35.23,-80.84),1801:(27.95,-82.46),1881:(26.64,-81.87),2010:(30.05,-90.69),2303:(28.71,-100.5),2304:(27.51,-99.51),2709:(33.77,-118.19),2801:(37.62,-122.38),2803:(36.75,-119.77),2805:(36.6,-121.89),2809:(37.77,-122.42),2820:(38.02,-122.13),2833:(39.53,-119.81),2901:(46.19,-123.83),2903:(43.37,-124.22),2904:(45.52,-122.68),2907:(43.62,-116.2),2908:(45.64,-122.66),3001:(47.61,-122.33),3004:(48.99,-122.75),3005:(48.75,-122.48),3006:(47.98,-122.2),3009:(49.0,-122.26),3010:(48.5,-122.61),3019:(49.0,-119.46),3022:(47.66,-117.43),3301:(49.0,-104.57),3302:(49.0,-116.18),3303:(40.76,-111.89),3304:(47.5,-111.3),3307:(39.74,-104.99),3309:(49.0,-105.41),3310:(49.0,-111.96),3316:(49.0,-113.38),3318:(49.0,-115.06),3401:(48.97,-97.24),3402:(49.0,-97.2),3403:(49.0,-102.55),3404:(49.0,-97.56),3406:(49.0,-102.26),3407:(49.0,-97.91),3414:(49.0,-101.63),3417:(49.0,-103.81),3420:(49.0,-102.99),3422:(49.0,-100.05),3423:(48.91,-95.31),3426:(48.85,-95.76),3481:(46.92,-96.82),3501:(44.98,-93.27),3601:(46.79,-92.1),3602:(46.59,-90.88),3604:(48.6,-93.4),3608:(46.72,-92.1),3708:(42.73,-87.78),3801:(42.33,-83.05),3802:(42.98,-82.42),3901:(41.88,-87.63),3902:(40.69,-89.59),3906:(41.98,-87.9),5301:(29.76,-95.37),5311:(28.95,-95.36),5502:(35.22,-101.83)}
def imports():
    fs=sorted(glob.glob(R+'/data/imports/*.xlsx'))
    # an annual file replaces that year's monthly files
    yrs={os.path.basename(f)[:4] for f in fs if len(os.path.basename(f))==9}
    fs=[f for f in fs if len(os.path.basename(f))==9 or os.path.basename(f)[:4] not in yrs]
    with ProcessPoolExecutor(4) as p: d=pd.concat(p.map(pd.read_excel,fs),ignore_index=True)
    d['m']=pd.to_datetime(d.RPT_PERIOD).dt.strftime('%Y-%m')
    d['R_S_NAME']=d.R_S_NAME.str.strip()
    months=sorted(d.m.unique()); mi={m:i for i,m in enumerate(months)}
    n=d[d.PROD_CODE.isin(NGL)].copy(); n['p']=n.PROD_CODE.map(NGL)
    cos=sorted(d.R_S_NAME.unique()); ci={c:i for i,c in enumerate(cos)}
    prods=['Propane','Normal butane','Isobutane','Natural gasoline','Propylene','Butylene']
    ports=n.sort_values('m').drop_duplicates('PORT_CODE',keep='last')
    pc=list(ports.PORT_CODE); pi={c:i for i,c in enumerate(pc)}
    ctry=sorted(n.CNTRY_NAME.unique()); ki={c:i for i,c in enumerate(ctry)}
    g=n.groupby(['m','R_S_NAME','p','PORT_CODE','CNTRY_NAME']).QUANTITY.sum()
    rows=[[mi[a],ci[b],prods.index(c),pi[e],ki[f],int(q)] for (a,b,c,e,f),q in g.items()]
    d['grp']=d.PROD_CODE.map(lambda c:0 if c==25 else 1 if c in NGL else 2)
    t=d.pivot_table(index=['m','R_S_NAME'],columns='grp',values='QUANTITY',aggfunc='sum',fill_value=0).reindex(columns=[0,1,2],fill_value=0)
    tot=[[mi[a],ci[b],int(v[0]),int(v[1]),int(v[2])] for (a,b),v in zip(t.index,t.values)]
    return dict(months=months,cos=cos,prods=prods,ctry=[c.title() for c in ctry],
      ports=[[r.PORT_CITY.strip(),int(r.PORT_PADD),*(PORT.get(r.PORT_CODE) or (None,None))] for r in ports.itertuples()],rows=rows,tot=tot)
def gas():
    B=plants.load(R+'/data/gas_plants')
    ms=sorted({m for _,m in B if m>='2025-07'})
    n=collections.Counter(m for _,m in B); ms=[m for m in ms if n[m]>=100]   # drops mis-dated stragglers
    mi={m:i for i,m in enumerate(ms)}; S=sorted({s for s,m in B if m in mi}); si={s:i for i,s in enumerate(S)}
    cls=['Propane','Butane','Ethane','Natural gasoline','Raw NGL mix','Condensate']
    buy={};rows=[];prod=[];filed=[];meta=[None]*len(S)
    for (s,m),x in sorted(B.items(),key=lambda k:k[0][1]):
        if m not in mi: continue
        la,lo=plants.f0(x['Latitude']),plants.f0(x['Longtitude'])
        if lo>0: lo=-lo
        ok=25<la<37 and -107<lo<-93 and (la,lo)!=(30.0,-100.0)
        meta[si[s]]=[x['Facility Name'].strip().title(),s,(x['County'] or '').title(),round(la,3) if ok else None,round(lo,3) if ok else None]
        filed.append([mi[m],si[s]]); c=collections.Counter()
        for l in x.get('Section VIII: Liquid Operation Statement') or []:
            v=plants.f0(l['Delivered Barrels'])
            if v>0: c[plants.canon(l['Company']),plants.cls(l['Commodity'],l['Other Commodity Description'])]+=v
        for (b,k),v in c.items(): rows.append([mi[m],si[s],buy.setdefault(b,len(buy)),cls.index(k),round(v)])
        for l in x.get('Section V: Plant Liquid Hydrocarbon Production') or []:
            p=plants.f0(l['6. Propane'])
            if p>0: prod.append([mi[m],si[s],round(p)])
    return dict(months=ms,plants=meta,buyers=list(buy),cls=cls,rows=rows,prod=prod,filed=filed)
def cap():
    f=sorted(glob.glob(R+'/data/refinery/refcap*.xlsx'))[-1]; d=pd.read_excel(f); out={}
    for r in d.itertuples():
        k=(r.COMPANY_NAME,r.SITE,r.STATE_NAME); o=out.setdefault(k,dict(n=f'{str(r.SITE).title()} ({str(r.CORPORATION).title()})',co=str(r.COMPANY_NAME).title(),st=str(r.STATE_NAME),d=str(r.RDIST_LABEL),p=r.PADD,u={}))
        s=r.SUPPLY.lower(); q=0 if r.QUANTITY!=r.QUANTITY else int(r.QUANTITY)
        c='next' if 'next year' in s else 'bcd' if 'calendar day' in s else 'bsd' if 'day' in s else None
        if c is None: continue
        key=r.PRODUCT.capitalize()
        if 'atmospheric' in s:
            q0=r.PRODUCT.upper(); c='next' if 'NEXT' in q0 or 'PROJECTED' in q0 else c
            key='Operating crude capacity' if q0.startswith('OPERATING') else 'Idle crude capacity' if q0.startswith('IDLE') else 'Crude distillation'
        o['u'].setdefault(key,{})[c]=q
    return sorted(out.values(),key=lambda o:-(o['u'].get('Crude distillation',{}).get('bcd') or 0)), '20'+os.path.basename(f)[6:8]
if __name__=='__main__':
    c,cy=cap()
    D=dict(built=datetime.date.today().isoformat(),imp=imports(),gas=gas(),cap=c,capYear=cy,util=json.load(open(R+'/data/refinery/utilization.json')),
      r1=[[k,n,d] for k,(n,d) in P1.items()],buy=BUY,us=json.load(open(R+'/data/states-10m.json')),world=json.load(open(R+'/data/countries-110m.json')))
    w=D['world']['objects']; w.pop('land',None); w['countries']['geometries']=[g for g in w['countries']['geometries'] if g.get('id') in('124','484')]
    D['us']['objects'].pop('nation',None)
    h=open(R+'/scripts/template.html').read().replace('/*DATA*/null',json.dumps(D,separators=(',',':'),default=int).replace('</','<\\/'))
    open(R+'/index.html','w').write(h)
    print('index.html',round(len(h)/1e6,1),'MB | imports',D['imp']['months'][0],'to',D['imp']['months'][-1],len(D['imp']['rows']),'rows | plants',D['gas']['months'][0],'to',D['gas']['months'][-1],len(D['gas']['rows']),'rows,',len(D['gas']['buyers']),'buyers | refineries',len(c))
    print(json.dumps(c[0])[:900])
