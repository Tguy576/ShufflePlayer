"""Runs one long scripted session against a server version and records every answer (random/time fields blanked)."""
import sys,os,json,time,io,re,random,shutil
app=os.path.abspath(sys.argv[1]); sys.path.insert(0,app); os.chdir(app)
import server, uuid as U
n=[0]
class F:                     # deterministic ids so the two runs can be compared
    def __init__(s): n[0]+=1; s.hex=f"{n[0]:032x}"[::-1]
server.uuid.uuid4=F
T=[1.80e9]
c=server.app.test_client(); out=[]; r=random.Random(3)
def clean(x):
    if isinstance(x,dict): return {k:('T' if k in('server_time','received','phone_synced','made','path') else clean(v)) for k,v in x.items() if k!='boot'}
    if isinstance(x,list): return [clean(v) for v in x]
    return x
def rec(tag,resp):
    j=resp.get_json(silent=True); 
    s=json.dumps(clean(j),sort_keys=True) if j is not None else (resp.data[:200].decode('latin1') if len(resp.data)<5e5 else str(len(resp.data)))
    s=re.sub(r'"added": \d{10}|"t": 1[89]\d{11}|"cover": \d+|: 1[789]\d{8}\.\d+','"TIME"',s)
    s=re.sub(r'(?:"nmt": |"t": |\'made\': )179\d+','NOW',s); s=re.sub(r'("audio_rev": \{)[^}]*','\\1',s)
    out.append((tag,resp.status_code,s)); return j
def G(u,**q): return rec('GET '+u+str(q),c.get(u,query_string=q))
def P(u,q={},**j): return rec('POST '+u+str(q)+str(j)[:80],c.post(u,query_string=q,json=j))
def lib():
    j=G('/api/library')
    if hasattr(server,'compact_library'):
        k=c.get('/api/library?compact=1').get_json(); st=k.pop('stamp'); so=k.pop('songs'); 
        for f in k['folders']: f['songs']=[so[i] for i in f['songs']]
        k['server_time']=j['server_time']; assert k==j,'compact differs'
        assert c.get('/api/library?compact=1&have='+st).get_json()['same'] is True
    return j
L=lib(); lib()
ALL=[s['file'] for f in L['folders'] if f['all'] for s in f['songs']]; fs=[f['name'] for f in L['folders'] if not f['all']]
G('/api/folders'); G('/api/folder/'+fs[0]); G('/api/folder/nope'); G('/api/version')
for f in r.sample(ALL,15): G('/api/lyrics',file=f)
G('/api/lyrics',file='nope.mp3'); G('/api/lyrics/download',file=ALL[0]); G('/music/x/'+ALL[3]); G('/music/x/'+ALL[3].upper()); G('/music/x/../server.py'); G('/music/x/%2e%2e%2fserver.py')
def upl(folder,name,data): return rec('upload '+name,c.post('/api/upload',query_string={'folder':folder},data={'files':(io.BytesIO(data),name)},content_type='multipart/form-data'))
a=open(os.path.join(server.all_dir(),ALL[5]),'rb').read()
upl(fs[0],'brand new.mp3',b'new'*50); lib(); upl(fs[1],'brand new.mp3',b'new'*50); lib(); upl(fs[1],'brand new.mp3',b'other'*50); lib()
upl(fs[2],'copy of five.mp3',a); lib(); upl('All Songs','copy.mp3',a); upl(fs[2],'bad.txt',a); upl(fs[2],'copy of five.mp3',a); lib()
P('/api/song-name',file=ALL[7],name='My name',t=1800000000000); lib(); P('/api/song-name',file=ALL[7],name='Older',t=1700000000000); P('/api/song-name',file='zz',name='q')
P('/api/lyrics',file=ALL[8],text='[0:01.0] hi',t=1800000000001); lib(); G('/api/lyrics',file=ALL[8]); P('/api/lyrics',file=ALL[8],text='',t=1800000000002); lib(); G('/api/lyrics',file=ALL[8])
P('/api/folder-create',name='Zed',id='abcd1234'); lib(); P('/api/folder-create',name='zed'); P('/api/folder-create',name='Zed',auto=True); P('/api/folder-create',name='Zed',id='abcd1234')
P('/api/link',folder='Zed',files=[ALL[1].upper(),ALL[2],'zz']); lib(); P('/api/folder-rename',id='abcd1234',new='zED'); lib()
P('/api/delete',folder='zED',files=[ALL[1]]); lib(); P('/api/delete',folder='All Songs',files=[ALL[2],ALL[9],'zz']); lib()
P('/api/reset-odds',folder=fs[3]); lib()
# changes made in "File Explorer"
open(os.path.join(server.MUSIC_DIR,fs[4],'dropped.mp3'),'wb').write(b'drop'*99); lib(); lib()
open(os.path.join(server.MUSIC_DIR,'loose.mp3'),'wb').write(b'loose'*99); lib()
open(os.path.join(server.all_dir(),'direct.mp3'),'wb').write(b'direct'*99); lib()
open(os.path.join(server.all_dir(),ALL[11]),'ab').write(b'grown'); lib(); os.remove(os.path.join(server.all_dir(),ALL[12])); lib(); G('/api/lyrics',file=ALL[12]); G('/music/x/'+ALL[12])
os.makedirs(os.path.join(server.MUSIC_DIR,'By hand')); lib(); os.rename(os.path.join(server.MUSIC_DIR,'By hand'),os.path.join(server.MUSIC_DIR,'By hand 2')); lib(); shutil.rmtree(os.path.join(server.MUSIC_DIR,'By hand 2')); lib()
rec('cover',c.post('/api/folder-cover',query_string={'folder':fs[0]},data=b'\xff\xd8\xff123')); lib(); P('/api/folder-cover-remove',name=fs[0]); lib()
rec('replace',c.post('/api/replace',query_string={'file':ALL[20]},data={'file':(io.BytesIO(b'REPL'*77),'x.wav')},content_type='multipart/form-data')); lib()
rec('replace',c.post('/api/replace',query_string={'file':ALL[21]},data={'file':(io.BytesIO(b'REPL'*78),'x.mp3')},content_type='multipart/form-data')); lib()
P('/api/server-settings',extensions=['.mp3'],default_folder='Inbox'); lib(); P('/api/server-settings',extensions=['.mp3','.wav','.m4a','.aac']); lib(); G('/api/server-settings'); G('/')
P('/api/server-settings',iphone_mode='safari'); G('/'); G('/manifest.json'); P('/api/server-settings',iphone_mode='app'); lib()
G('/api/duplicates'); P('/api/merge',keep=ALL[30],remove=[ALL[31],'zz']); lib()
L=lib(); fl=L['folders']
def st(mode): return {"settings":{"strictness":1.5},"songNames":{fl[0]['songs'][0]['id']:'phone name'},"favs":{s['id']:1 for s in fl[0]['songs'][:9]},"skips":{fl[0]['songs'][1]['id']:[1,2]},"songFx":{fl[0]['songs'][2]['id']:{"eq":"P"}},"eqPresets":[{"name":"P"},{"name":"Q"}],
 "folders":{f['id']:{"mode":mode,"current":(f['songs'] or [{'id':0}])[0]['id'],"weights":{s['id']:(i%7)/2 for i,s in enumerate(f['songs'])},"deck":[s['id'] for s in f['songs'][::3]],"pins":{s['id']:4 for s in f['songs'][3:5]}} for f in fl}}
for m in ('smart','deck','random','order'):
    P('/api/backup',device_id='d1',device_name='D',state=st(m),cached=[s['id'] for s in fl[1]['songs'][:5]])
    for f in fl[:5]: G('/api/folder/'+f['name'])
P('/api/backup',device_id='d2',device_name='E',state=st('smart')); G('/api/backup'); G('/api/devices'); G('/api/folder/'+fl[1]['name'],device='d1')
P('/api/intent'); G('/api/intent',play=fs[0].upper()); G('/api/intent/take'); G('/api/intent/take')
e=P('/api/export',state=st('smart')); d=c.post('/api/export',json={'state':st('smart')}).get_json()['path']; man=json.load(open(d+'/export.json')); out.append(('manifest',0,re.sub(r'"added": \d+','',json.dumps(clean(man),sort_keys=True))))
man['songs'].append({'file':'imported.mp3','bytes':5,'in_export':True}); man['folders'].append({'name':'Imp','songs':['imported.mp3',man['songs'][0]['file']]})
s=P('/api/import/start',**man); rec('impfile',c.post('/api/import/file',query_string={'job':s['job'],'path':'songs/imported.mp3'},data=b'IMP'*50)); P('/api/import/apply',job=s['job']); 
j=lib(); P('/api/folder-delete',id='abcd1234'); lib(); P('/api/folder-delete',id='abcd1234')
rec('sepexp',c.post('/api/sep/export',query_string={'name':'My Mix','from':ALL[40]},data=b'RIFFxx'*50)); lib()
G('/api/sep/status',file=ALL[41])
json.dump(out,open(sys.argv[2],'w'))
