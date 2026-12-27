import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
s=open(DEV+'/base/web/manage.html',encoding='utf-8',newline='').read(); CR='\r\n' in s; s=s.replace('\r\n','\n')
def R(a,b):
    global s; assert s.count(a)==1,(s.count(a),a[:80]); s=s.replace(a,b)
R('''  <label class="fld">Folder for loose songs<br><span class="muted">Songs dropped straight into the music folder go into All Songs and are also added to this folder.</span>
    <input id="setFolder"></label>
''','')
R("$('setFolder').value = ps.default_folder; ",""); R("{default_folder: $('setFolder').value, extensions, port}","{extensions, port}")
open(APP+'/web/manage.html','w',encoding='utf-8',newline='').write(s.replace('\n','\r\n') if CR else s); print('manage ok')
