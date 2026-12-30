"""Refuse to publish a build that lost data compared with the last committed page."""
import json,os,re,subprocess,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def facts(h):
    i=h.index('const D=')+8; D=json.JSONDecoder().raw_decode(h[i:].replace('<\\/','</'))[0]
    return {'import months':len(D['imp']['months']),'import rows':len(D['imp']['rows']),'gas plant months':len(D['gas']['months']),'gas plant rows':len(D['gas']['rows']),'refineries':len(D['cap']),'utilization months':len(D['util']['United States'])}
new=facts(open(R+'/index.html').read())
p=subprocess.run(['git','-C',R,'show','HEAD:index.html'],capture_output=True)
old=facts(p.stdout.decode()) if p.returncode==0 else {}
print('now',new,'\nwas',old)
bad=[k for k in new if not new[k] or new[k]<old.get(k,0)*.9]
if bad: sys.exit('build lost data: '+', '.join(bad))
