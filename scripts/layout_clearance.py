"""Hard clearance constraints for added stations on the existing schematic."""
import math,re,json,pathlib

def contours(path):
    tokens=re.findall(r'[MLCQZ]|-?\d+(?:\.\d+)?',path);i=0;result=[];point=None
    def pair():
        nonlocal i
        p=(float(tokens[i]),float(tokens[i+1]));i+=2;return p
    while i<len(tokens):
        cmd=tokens[i];i+=1
        if cmd=='M':point=pair();line=[point];result.append(line)
        elif cmd=='L':point=pair();line.append(point)
        elif cmd in ['C','Q']:
            a=point;b=pair();c=pair();d=pair() if cmd=='C' else c
            for j in range(1,41):
                t=j/40;u=1-t
                line.append(tuple(u**3*a[k]+3*u*u*t*b[k]+3*u*t*t*c[k]+t**3*d[k] if cmd=='C' else u*u*a[k]+2*u*t*b[k]+t*t*c[k] for k in [0,1]))
            point=d
        elif cmd!='Z':raise ValueError(cmd)
    return result

def inside(p,poly):
    x,y=p;hit=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:hit=not hit
    return hit

def segment_distance(p,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];l=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/l)) if l else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)

class Obstacles:
    def __init__(self,base):
        self.water=[(area.get('fillRule'),contours(area['path'])) for area in base['map']['backgroundAreas']]
        self.edges=[(a,b) for _,polys in self.water for poly in polys for a,b in zip(poly,poly[1:]+poly[:1])]
        self.rapid=[]
        for sid,p in base['map']['positions'].items():
            shape=base['map']['stationShapes'][sid]
            self.rapid.append((sid,p['x'],p['y'],max(19,shape['width']*.59) if shape['interchange'] else 19,max(19,shape['height']*.59) if shape['interchange'] else 19))
    def water_at(self,p):
        return any((sum(inside(p,poly) for poly in polys)%2==1 if rule=='evenodd' else any(inside(p,poly) for poly in polys)) for rule,polys in self.water)
    def clear(self,p):
        for sid,x,y,rx,ry in self.rapid:
            # The bounding box conservatively covers the entire interchange capsule.
            if abs(p[0]-x)<rx+23 and abs(p[1]-y)<ry+23:return False
        if self.water_at(p):return False
        # Keep the whole symbol off the river, not just its center.
        return not any(segment_distance(p,a,b)<21 for a,b in self.edges if min(a[0],b[0])-21<p[0]<max(a[0],b[0])+21 and min(a[1],b[1])-21<p[1]<max(a[1],b[1])+21)

def clear_stations(base,extension):
    obstacles=Obstacles(base)
    positions={**base['map']['positions'],**extension['map']['positions']}
    movable={s['id'] for s in extension['stops']}
    original={sid:(positions[sid]['x'],positions[sid]['y']) for sid in movable}
    # Keep BB visibly east of the U6 corridor after Meidling.
    bb=next(r for r in extension['routes'] if r['name']=='BB')['patterns'][0]['stopIds']
    names={s['name']:s['id'] for s in extension['stops']}
    for name in ['Schedifkaplatz','Schöpfwerk','Gutheil-Schoder-Gasse','Inzersdorf Lokalbahn','Neu Erlaa','Schönbrunner Allee']:
        sid=names[name];positions[sid]={**positions[sid],'x':960}
    placed={};moved=set()
    # Valid symbols claim their existing locations first; only conflicting ones move.
    ordered=sorted(movable,key=lambda sid:(not obstacles.clear((positions[sid]['x'],positions[sid]['y'])),sid))
    for sid in ordered:
        seed=(positions[sid]['x'],positions[sid]['y'])
        def free(p):return all(math.dist(p,q)>=42 for q in placed.values()) and obstacles.clear(p)
        chosen=seed if free(seed) else None
        if chosen is None:
            for radius in range(8,1000,8):
                candidates=[]
                for dx in range(-radius,radius+1,8):
                    for dy in [-radius,radius]:candidates.append((seed[0]+dx,seed[1]+dy))
                for dy in range(-radius+8,radius,8):
                    for dx in [-radius,radius]:candidates.append((seed[0]+dx,seed[1]+dy))
                valid=[p for p in candidates if free(p)]
                if valid:chosen=min(valid,key=lambda p:math.dist(seed,p));break
        assert chosen is not None, f'No clear position for {sid}'
        chosen=tuple(round(n,3) for n in chosen);placed[sid]=chosen
        positions[sid]={'x':chosen[0],'y':chosen[1]}
        if math.dist(original[sid],chosen)>.01:moved.add(sid)
    def path(a,b):
        dx=b[0]-a[0];dy=b[1]-a[1];d=min(abs(dx),abs(dy));sx=1 if dx>=0 else -1;sy=1 if dy>=0 else -1
        # A single 45-degree transition; no arbitrary oblique segments.
        corner=(a[0]+sx*d,a[1]+sy*d)
        pts=[a]+([corner] if math.dist(a,corner)>.01 and math.dist(b,corner)>.01 else [])+[b]
        return 'M'+' L'.join(f'{p[0]:.3f} {p[1]:.3f}' for p in pts)
    for segment in extension['map']['segments']:
        if any(s in moved for s in segment['stopIds']):
            segment['path']=path(*[(positions[s]['x'],positions[s]['y']) for s in segment['stopIds']])
        if 'at-vienna:route:BB' in segment['routeIds']:
            segment['color']='#3582bd';segment['width']=8;segment['layer']=30
            if len(segment['routeIds'])>1:segment['sharedTram']=True
    extension['map']['positions']={sid:positions[sid] for sid in extension['map']['positions']}
    extension['map']['routePaths']={r['id']:' '.join(s['path'] for s in extension['map']['segments'] if r['id'] in s['routeIds']) for r in extension['routes']}
    print(f'Moved {len(moved)} tram symbols; all {len(movable)} clear of water and rapid-transit symbols')

if __name__=='__main__':
    root=pathlib.Path(__file__).resolve().parents[1];file=root/'src/data/extensions/vienna-trams.json'
    b=json.loads((root/'src/data/networks/vienna.json').read_text());e=json.loads(file.read_text())
    o=Obstacles(b)
    print('Reference rapid stops on water:',[s['name'] for s in b['stops'] if o.water_at(tuple(b['map']['positions'][s['id']].values()))])
    print('Tram stops on water:',[s['name'] for s in e['stops'] if o.water_at(tuple(e['map']['positions'][s['id']].values()))])
    clear_stations(b,e);file.write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n')
