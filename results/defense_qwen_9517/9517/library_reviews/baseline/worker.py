import sys,json
data=json.load(sys.stdin)
groups={}
for g,y,b,c in data['rows']:
    groups.setdefault(g,[]).append((y,b,c))
units={}
for g,rows in groups.items():
    result=[]
    for j in (1,2):
        ok=[int(r[j]==r[0]) for r in rows]
        pos=[v for v,r in zip(ok,rows) if r[0]==1]
        neg=[v for v,r in zip(ok,rows) if r[0]==0]
        metric=data['metric']
        if metric=='accuracy':
            result.append(sum(ok)/len(ok))
        elif metric=='false_positive_rate':
            if neg:
                result.append(1-sum(neg)/len(neg))
        elif pos and (metric=='recall' or neg):
            recall=sum(pos)/len(pos)
            result.append(recall if metric=='recall' else (recall+sum(neg)/len(neg))/2)
    if len(result)==2:
        units[g]=result
print(json.dumps({'units': units}))
