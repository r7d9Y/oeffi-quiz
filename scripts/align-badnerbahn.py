"""Build paired BB/tram lanes from one reviewed city corridor, without lane changes."""
import json,math,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=ROOT/'scripts/reference/vienna-full-plan.json';r=json.loads(p.read_text());e=json.loads((ROOT/'src/data/extensions/vienna-trams.json').read_text())
bb=next(rt for rt in e['routes'] if rt['name']=='BB');ids=bb['patterns'][0]['stopIds'];ids=ids[:ids.index('at-vienna:tram-stop:schönbrunnerallee')+1]
line=[[1233.506,921.052],[1233.506,1010.132],[1106.345,1137.293],[1135.331,1187.497],[1036.112,1244.781],[955.236,1244.781],[944.723,1226.620],[838.490,1226.620],[838.490,1244.781],[777.091,1244.781],[777.091,1259.196],[763.612,1259.196],[763.612,1277.795],[792.449,1277.795],[792.449,1405.752],[904.139,1470.236],[904.12,1630]]
lengths=[0]
for a,b in zip(line,line[1:]):lengths.append(lengths[-1]+math.dist(a,b))
def project(p):
 opts=[]
 for i,(a,b) in enumerate(zip(line,line[1:])):
  v=[b[k]-a[k] for k in (0,1)];t=max(0,min(1,sum((p[k]-a[k])*v[k] for k in (0,1))/sum(x*x for x in v)));q=[a[k]+t*v[k] for k in (0,1)];opts.append((math.dist(p,q),lengths[i]+t*math.dist(a,b),q))
 return min(opts)[1:]
ports={}
for sid in ids:
 a=r['anchors'][sid];ports[sid]=project([a['x'],a['y']])
ports['at-vienna:stop:17']=(lengths[10],line[10])
ports['at-vienna:tram-stop:schedifkaplatz']=project([763.612,1270.235])
assert all(ports[b][0]>ports[a][0] for a,b in zip(ids,ids[1:]))
# Insert stops before offsetting, so adjacent segments share exact miter joins.
vertices=sorted([(d,p,None) for d,p in zip(lengths,line)]+[(d,p,sid) for sid,(d,p) in ports.items()],key=lambda item:item[0])
ps=[];indices={}
for d,p0,sid in vertices:
 if not ps or math.dist(ps[-1],p0)>.001:ps.append(p0)
 if sid:indices[sid]=len(ps)-1
normals=[]
for a,b in zip(ps,ps[1:]):
 dx,dy=b[0]-a[0],b[1]-a[1];ln=math.hypot(dx,dy);normals.append([-dy/ln,dx/ln])
def offset(distance):
 result=[]
 for i,p0 in enumerate(ps):
  a=normals[max(0,i-1)];b=normals[min(i,len(normals)-1)];den=1+a[0]*b[0]+a[1]*b[1]
  assert den>.2,'Corridor must not reverse'
  result.append([round(p0[k]+distance*(a[k]+b[k])/den,3) for k in (0,1)])
 return result
lanes={1:offset(3),-1:offset(-3)}
rc=r.setdefault('routeConnections',{})
for rt in e['routes']:
 for pattern in rt['patterns']:
  for a,b in zip(pattern['stopIds'],pattern['stopIds'][1:]):
   if a not in indices or b not in indices:continue
   if abs(ids.index(a)-ids.index(b))!=1:continue
   i,j=indices[a],indices[b];lane=lanes[1 if rt['name']=='BB' else -1];path=lane[min(i,j):max(i,j)+1]
   if i>j:path=list(reversed(path))
   rc.setdefault(rt['id'],{})[a+'|'+b]=path
for sid,(_,p0) in ports.items():
 if ':tram-stop:' in sid:
  shared=any(rt['name']!='BB' and sid in rt['stopIds'] for rt in e['routes'])
  # Shared markers sit between the two lanes; BB-only markers sit on blue.
  marker=p0 if shared else lanes[1][indices[sid]]
  r.setdefault('stationPositions',{})[sid]={'x':marker[0],'y':marker[1]}
# Continue from the same offset port when leaving the city corridor.
last=ids[-1];following=bb['patterns'][0]['stopIds'][len(ids)]
next_anchor=r['anchors'][following]
rc.setdefault(bb['id'],{})[last+'|'+following]=[
 lanes[1][indices[last]], [next_anchor['x'],next_anchor['y']]
]
# The opposite-direction Karlsplatz stop is on the same two north/south lanes.
karls='at-vienna:stop:31';oper=ids[0];ressel=ids[1]
for rt in e['routes']:
 side=1 if rt['name']=='BB' else -1; x=1233.506-3*side
 for pat in rt['patterns']:
  for a,b in zip(pat['stopIds'],pat['stopIds'][1:]):
   if a==karls and b==oper:rc.setdefault(rt['id'],{})[a+'|'+b]=[[x,958.895],[x,921.052]]
   if a==ressel and b==karls:
    path=list(reversed(lanes[side][:indices[ressel]+1]));path[-1]=[x,958.895];rc.setdefault(rt['id'],{})[a+'|'+b]=path
p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print('Aligned the BB and shared tram sections with continuous parallel lanes.')
