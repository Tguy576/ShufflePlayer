import sys,os,json,time,statistics as S,io,re
sys.argv[1]=os.path.abspath(sys.argv[1]); sys.path.insert(0,sys.argv[1]); os.chdir(sys.argv[1]); new="new" in os.path.basename(sys.argv[1])
import server
c=server.app.test_client()
def ms(f,n):
    f(); f(); t=[]
    for _ in range(n):
        a=time.perf_counter(); f(); t.append((time.perf_counter()-a)*1000)
    return round(S.median(t),3)
R={}
a=time.perf_counter(); L=c.get('/api/library').get_json(); R['library, first ever (reads every song length)']=round((time.perf_counter()-a)*1000,1)
N=len(next(f for f in L['folders'] if f['all'])['songs']); k=3 if (N>1000 and not new) else 15
time.sleep(.1)
R['is_song (1 file)']=ms(lambda:server.is_song(os.path.join(server.all_dir(),'x.txt' if 0 else song)),200) if (song:=[f for f in L['folders'] if f['all']][0]['songs'][N//2]['file']) else 0
R['all_songs']=ms(server.all_songs,k)
R['tidy']=ms(server.tidy,k)
R['build_library, nothing changed']=ms(server.build_library,k)
def ch():
    p=os.path.join(server.all_dir(),song); os.utime(p,(time.time()-9e5,)*2); server.build_library()
R['build_library, a song changed']=ms(ch,k)
R['GET /api/library']=ms(lambda:c.get('/api/library').data,k)
if new:
    j=c.get('/api/library?compact=1').get_json(); assert 'stamp' in j
    R['GET /api/library (as the app asks now)']=ms(lambda:c.get('/api/library?compact=1&have='+j['stamp']).data,k)
u='/music/All%20Songs/'+__import__('urllib.parse').parse.quote(song)
R['GET song (range request)']=ms(lambda:c.get(u,headers={'Range':'bytes=0-99'}).data,k*3)
R['GET /api/lyrics']=ms(lambda:c.get('/api/lyrics',query_string={'file':song}).data,k)
R['GET /api/folders']=ms(lambda:c.get('/api/folders').data,k)
big=max((f for f in L['folders'] if not f['all']),key=lambda f:f['count'])
# a device backup of realistic size
st={"folders":{f["id"]:{"mode":"deck","weights":{s["id"]:1.5 for s in f["songs"]},"deck":[s["id"] for s in f["songs"]]} for f in L["folders"]},"log":[["x"*16,1,2]]*1500}
bk={"device_id":"iph","device_name":"iPhone","state":st,"cached":[]}
R['POST /api/backup']=ms(lambda:c.post('/api/backup',json=bk).data,k)
time.sleep(.1)
R['GET /api/devices']=ms(lambda:c.get('/api/devices').data,k)
R['GET /api/folder/<name>']=ms(lambda:c.get('/api/folder/'+big['name']).data,k)
R['phone_chances, deck mode, All Songs']=ms(lambda:server.phone_chances(bk,'allsongs0001',next(f for f in L['folders'] if f['all'])['songs']),k)
R['GET /api/duplicates']=ms(lambda:c.get('/api/duplicates').data,3)
R['GET / (the app page)']=ms(lambda:c.get('/',headers={'Accept-Encoding':'gzip'}).data,30)
i=[0]
def up():
    i[0]+=1; r=c.post('/api/upload?folder=All%20Songs',data={'files':(io.BytesIO(b'ID3'+str(i[0]).encode()*40+os.urandom(30)),f'up {i[0]}.mp3')},content_type='multipart/form-data').get_json(); assert r['saved'],r
R['upload one song']=ms(up,k)
R['reset-odds POST']=ms(lambda:c.post('/api/reset-odds',json={'folder':big['name']}).data,k)
B={'library full':len(c.get('/api/library').data),'library gzip':len(c.get('/api/library',headers={'Accept-Encoding':'gzip'}).data),'page':len(c.get('/',headers={'Accept-Encoding':'gzip'}).data)}
if new: B['compact gzip']=len(c.get('/api/library?compact=1',headers={'Accept-Encoding':'gzip'}).data); B['compact']=len(c.get('/api/library?compact=1').data); B['unchanged']=len(c.get('/api/library?compact=1&have='+c.get('/api/library?compact=1').get_json()['stamp']).data)
json.dump({'songs':N,'ms':R,'bytes':B},open(sys.argv[2],'w'),indent=1)
