import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
import json
for n in (300,2000):
    a,b=(json.load(open(DEV+f'/bench/srv-{v}-{n}.json')) for v in ('base','new')); print('\n',n,'songs')
    for k,y in b['ms'].items():
        x=a['ms'].get(k, a['ms']['GET /api/library']); print(f"{k:48}{x:>10.3f} {y:>9.3f}  {x/max(y,1e-4):>7.1f}x")
    print(a['bytes'],b['bytes'])
