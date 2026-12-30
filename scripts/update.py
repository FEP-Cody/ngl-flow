"""Fetch any new EIA and Texas RRC files, then rebuild index.html.
Run:  python3 scripts/update.py      Needs: pip install -r requirements.txt
Downloads one file at a time. If a site refuses a request, it stops asking that site.
Exits 1 if any source could not be checked; what did arrive is still kept and built."""
import glob,io,json,os,re,subprocess,sys,time,zipfile
import pandas as pd
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EIA='https://www.eia.gov'; RRC='https://www.rrc.texas.gov'
def get(url):
    b=subprocess.run(['curl','-sSLf','--retry','2','--retry-delay','20','-m','120',url],stdin=subprocess.DEVNULL,capture_output=True)
    if b.returncode: raise RuntimeError(f'refused or failed: {url}: {b.stderr.decode()[-120:].strip()}')
    time.sleep(3); return b.stdout
def save(url,out):
    b=get(url)
    if not zipfile.is_zipfile(io.BytesIO(b)) or zipfile.ZipFile(io.BytesIO(b)).testzip(): raise RuntimeError(f'not a data file (site may be blocking): {url}')
    with open(out+'.part','wb') as f: f.write(b)
    os.replace(out+'.part',out); print('new',os.path.relpath(out,R))
def links(url,pat):
    r=sorted(set(re.findall(pat,get(url).decode('utf8','replace'))))
    if not r: raise RuntimeError(f'page has no data links, layout may have changed: {url}')
    return r
def imports():
    page=EIA+'/petroleum/imports/companylevel/'
    h=links(page,r'"(/petroleum/imports/companylevel/archive/(\d{4})/(?:\d{4}_(\d\d)/data/import|data/impa\d\dd)\.xlsx)"')
    for u,y,m in h:
        o=f'{R}/data/imports/{y}_{m}.xlsx' if m else f'{R}/data/imports/{y}.xlsx'
        if int(y)>=2018 and not os.path.exists(o) and not os.path.exists(f'{R}/data/imports/{y}.xlsx'): save(EIA+u,o)
def gas():
    for u in links(RRC+'/resource-center/research/data-sets-available-for-download/r-3-gas-processing-plants-report/',r'"(/media/[a-z0-9]+/r3dataload-[a-z]+-\d{4}\.zip)"'):
        o=f'{R}/data/gas_plants/{os.path.basename(u)}'
        if not os.path.exists(o): save(RRC+u,o)
def capacity():
    page=EIA+'/petroleum/refinerycapacity/'; have=max(os.path.basename(f) for f in glob.glob(R+'/data/refinery/refcap*.xlsx'))
    new=[u for u in links(page,r'"([^"]*refcap\d\d\.xlsx)"') if have<os.path.basename(u)<'refcap90']
    for u in new: save(EIA+u if u[0]=='/' else u if u.startswith('http') else page+u.removeprefix('./'),f'{R}/data/refinery/{os.path.basename(u)}')
def utilization():
    p=R+'/data/refinery/utilization.json'; old=json.load(open(p)); out={}
    for r,n in (('NUS','United States'),('R10','PADD 1 East Coast'),('R20','PADD 2 Midwest'),('R30','PADD 3 Gulf Coast'),('R40','PADD 4 Rockies'),('R50','PADD 5 West Coast'),('R3B','Texas Gulf Coast')):
        d=pd.read_excel(io.BytesIO(get(f'{EIA}/dnav/pet/xls/PET_PNP_UNC_DCU_{r}_M.xls')),sheet_name='Data 1',header=None)
        c=[i for i in range(d.shape[1]) if 'Percent Utilization' in str(d.iloc[2,i])][0]
        out[n]=[[pd.Timestamp(a).strftime('%Y-%m'),b] for a,b in zip(d.iloc[3:,0],d.iloc[3:,c]) if b==b and pd.Timestamp(a).year>=2007]
        if len(out[n])<len(old[n]): raise RuntimeError(f'utilization for {n} came back shorter than before')
    if out!=old:
        json.dump(out,open(p,'w')); print('new utilization to',out['United States'][-1][0])
bad=[]
for n,f in (('EIA imports',imports),('Texas gas plants',gas),('EIA refinery capacity',capacity),('EIA refinery utilization',utilization)):
    try: f(); print(n,'up to date')
    except Exception as e:
        bad.append(n); print(n,'NOT updated:',e)
        if os.environ.get('GITHUB_ACTIONS'): print(f'::error::{n} not updated: {e}')
subprocess.run([sys.executable,R+'/scripts/build.py'],check=True)
sys.exit(1 if bad else 0)
