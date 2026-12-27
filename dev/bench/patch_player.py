import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
import re,sys
BAD=[]
src=DEV+'/base/web/player.html'; dst=APP+'/web/player.html'
s=open(src,encoding='utf-8',newline='').read(); CR='\r\n' in s; s=s.replace('\r\n','\n')
def R(a,b):
    global s
    n=s.count(a)
    if n!=1: BAD.append((n,a[:170])); return
    s=s.replace(a,b)
def ALL(a,b,n):
    global s
    if s.count(a)!=n: BAD.append((s.count(a),n,a))
    s=s.replace(a,b)
G={'R':R,'ALL':ALL}
import os
for p in sorted(os.listdir(DEV+'/bench/parts')):
    if p.endswith('.py'):
        G['s']=s
        code=open(DEV+'/bench/parts/'+p).read()
        # share one 's' between the parts and the helpers
        exec(compile(code,p,'exec'),globals())
open(dst,'w',encoding='utf-8',newline='').write(s.replace('\n','\r\n') if CR else s)
for b in BAD: print('BAD',b)
print('ok',len(s),'CRLF' if CR else 'LF')
