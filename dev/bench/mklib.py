"""mklib.py <dest app dir> <songs> <folders>: a synthetic library (tiny but valid MP3s), same for both versions."""
import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
import sys,os,random,json,subprocess,uuid
dst,N,F=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
r=random.Random(7); m=os.path.join(dst,'music'); a=os.path.join(m,'All Songs'); os.makedirs(a,exist_ok=True)
seed=DEV+'/bench/seed.mp3'
if not os.path.exists(seed): subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','sine=440:d=1','-b:a','32k','-y',seed],check=True)
b=open(seed,'rb').read()
W="Night Drive River Glass Echo Summer Ghost Paper Neon Winter Gold Stone Heart Fire Rain Blue Silver Moon Road Dream Élan Ünder über Łoś".split()
A="The Lanterns|Mira Vale|Kato & Sun|Old Harbor|DJ Peel|Ana Rúa|Northline|Velvet Static".split('|')
names=[]
for i in range(N):
    n=f"{r.choice(A)} - {r.choice(W)} {r.choice(W)} {i}.mp3"; names.append(n)
    with open(os.path.join(a,n),'wb') as h: h.write(b+bytes(r.randrange(256) for _ in range(20))+b'\0'*(i%977))
    os.utime(os.path.join(a,n),(1.7e9+i*100,)*2)
def fold(name,songs):
    p=os.path.join(m,name); os.makedirs(p,exist_ok=True)
    open(os.path.join(p,'.folder-id'),'w').write(f"{abs(hash(name))%16**12:012x}" if 0 else __import__('hashlib').md5(name.encode()).hexdigest()[:12])
    json.dump(songs,open(os.path.join(p,'.songs.json'),'w'),indent=1)
open(os.path.join(a,'.folder-id'),'w').write('allsongs0001')
for f in range(F): fold(f"{r.choice(W)} mix {f}", r.sample(names,min(N,r.choice([15,40,80,150,300]))))
L=os.path.join(dst,'lyrics'); os.makedirs(L,exist_ok=True)
for n in r.sample(names,N//5):
    p=os.path.join(L,n[:-4]+'.txt'); open(p,'w').write('[0:01.00] la la\n[0:02.00] lo lo\n'); os.utime(p,(1.71e9,)*2)
ln=r.sample(names,20)
json.dump({"durations":{},"song_names":{n:{"name":"Renamed "+n[:6],"t":1700000000000} for n in r.sample(names,N//20)},
 "lyrics_links":{ln[i]:{"file":ln[i+10],"ranges":[[0,1]]} for i in range(10)},"lyrics_deleted":{ln[15]:1690000000000},"replaced":{f"old{i:013x}":f"new{i:013x}" for i in range(10)}},open(os.path.join(dst,'library-data.json'),'w'),indent=1)
json.dump({"port":8080},open(os.path.join(dst,'server-settings.json'),'w'))
for i in range(2,4):
    subprocess.run
