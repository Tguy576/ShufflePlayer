import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
import sys,shutil,os,json
r=sys.argv[1]; d=r+'/music/Real'; os.makedirs(d,exist_ok=True); names=[]
for i in (1,2,3):
    n=f"Real Song {i}.mp3"; shutil.copy(DEV+f'/bench/real{i}.mp3',r+'/music/All Songs/'+n); os.utime(r+'/music/All Songs/'+n,(1.69e9+i,)*2); names.append(n)
open(d+'/.folder-id','w').write('real00000001'); json.dump(names,open(d+'/.songs.json','w'))
