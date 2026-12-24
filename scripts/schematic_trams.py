"""Lay out tram corridors on horizontal, vertical and 45-degree axes.
Existing rapid-transit interchanges remain fixed. Degree-two stops are spaced
along corridors; shared tracks keep a single geometry across services.
"""
import math

def schematic_trams(base, extension):
    positions = {**base['map']['positions'], **extension['map']['positions']}
    fixed = set(base['map']['positions'])
    graph = {}; memberships = {}; terminals = set()
    for route in extension['routes']:
        for pattern in route['patterns']:
            seq=pattern['stopIds']; terminals.update([seq[0],seq[-1]])
            for a,b in zip(seq,seq[1:]):
                if a==b:continue
                graph.setdefault(a,set()).add(b);graph.setdefault(b,set()).add(a)
                memberships.setdefault(tuple(sorted([a,b])),set()).add(route['id'])
    seeds={s:(positions[s]['x'],positions[s]['y']) for s in graph}
    anchors={s for s,neighbors in graph.items() if len(neighbors)!=2 or s in fixed or s in terminals}
    for sid in anchors-fixed:
        p=positions[sid]
        positions[sid]={'x':round(p['x']/24)*24,'y':round(p['y']/24)*24}
    def xy(s):return (positions[s]['x'],positions[s]['y'])
    def distance(p,q):return math.hypot(p[0]-q[0],p[1]-q[1])
    def simplify(points):
        out=[]
        for p in points:
            if not out or distance(out[-1],p)>0.01:out.append(p)
        return out
    def candidates(a,b):
        dx=b[0]-a[0];dy=b[1]-a[1];sx=1 if dx>=0 else -1;sy=1 if dy>=0 else -1
        diagonal=min(abs(dx),abs(dy))
        if abs(dx)>=abs(dy):
            rest=abs(dx)-diagonal
            for t in [0,0.5,1]:yield simplify([a,(a[0]+sx*rest*t,a[1]),(a[0]+sx*(rest*t+diagonal),b[1]),b])
        else:
            rest=abs(dy)-diagonal
            for t in [0,0.5,1]:yield simplify([a,(a[0],a[1]+sy*rest*t),(b[0],a[1]+sy*(rest*t+diagonal)),b])
    def point_at(points,d):
        for a,b in zip(points,points[1:]):
            length=distance(a,b)
            if d<=length:return (a[0]+(b[0]-a[0])*d/length,a[1]+(b[1]-a[1])*d/length)
            d-=length
        return points[-1]
    used=set();chains=[]
    for start in sorted(anchors):
        for second in sorted(graph[start]):
            if tuple(sorted([start,second])) in used:continue
            chain=[start,second];used.add(tuple(sorted([start,second])))
            while chain[-1] not in anchors:
                nxt=next(s for s in graph[chain[-1]] if s!=chain[-2])
                used.add(tuple(sorted([chain[-1],nxt])));chain.append(nxt)
            chains.append(chain)
    # Closed loops with no junctions are uncommon but must not disappear.
    for edge in sorted(memberships):
        if edge not in used:chains.append(list(edge))
    edge_paths={}
    for chain in chains:
        a,b=xy(chain[0]),xy(chain[-1])
        options=list(candidates(a,b))
        # Alternative parallel corridors prevent one-way branches and nearby
        # interchange symbols collapsing onto one another.
        for shift in [0, -32, 32, -64, 64]:
            mx=(a[0]+b[0])/2+shift;my=(a[1]+b[1])/2+shift
            options.extend([simplify([a,(mx,a[1]),(mx,b[1]),b]),
                            simplify([a,(a[0],my),(b[0],my),b])])
        obstacles=[xy(s) for s in positions if s not in chain]
        def cost(points):
            length=sum(distance(a,b) for a,b in zip(points,points[1:]))
            samples=[point_at(points,length*i/(len(chain)-1)) for i in range(len(chain))]
            fit=sum(distance(p,seeds[s])**2 for p,s in zip(samples,chain))
            clearance=sum(max(0,28-distance(p,q))**2 for p in samples[1:-1] for q in obstacles)
            clearance += sum(max(0,28-distance(p,q))**2 for i,p in enumerate(samples)
                             for q in samples[i+1:])
            spacing=max(0,26*(len(chain)-1)-length)**2
            return fit + 100*clearance + 20*spacing + 90*max(0,len(points)-2)
        points=min(options,key=cost)
        cumulative=[0]
        for a,b in zip(points,points[1:]):cumulative.append(cumulative[-1]+distance(a,b))
        length=cumulative[-1]
        for i,sid in enumerate(chain):
            if sid not in fixed:
                p=point_at(points,length*i/(len(chain)-1))
                positions[sid]={'x':round(p[0],3),'y':round(p[1],3)}
        for i,(a,b) in enumerate(zip(chain,chain[1:])):
            lo=length*i/(len(chain)-1);hi=length*(i+1)/(len(chain)-1)
            line=[xy(a)]+[p for p,d in zip(points,cumulative) if lo+0.01<d<hi-0.01]+[xy(b)]
            edge_paths[tuple(sorted([a,b]))]=line
    def rounded(points):
        def fmt(p):return f'{p[0]:.3f} {p[1]:.3f}'
        path='M'+fmt(points[0])
        for a,b,c in zip(points,points[1:],points[2:]):
            radius=min(8,distance(a,b)/3,distance(b,c)/3)
            before=tuple(b[k]+(a[k]-b[k])*radius/distance(a,b) for k in [0,1])
            after=tuple(b[k]+(c[k]-b[k])*radius/distance(b,c) for k in [0,1])
            path+=' L'+fmt(before)+' Q'+fmt(b)+' '+fmt(after)
        return path+' L'+fmt(points[-1])
    segments=[]
    for edge,route_ids in sorted(memberships.items()):
        bb='at-vienna:route:BB' in route_ids
        segments.append({'id':'tram-'+str(len(segments)),'stopIds':list(edge),'path':rounded(edge_paths[edge]),'routeIds':sorted(route_ids),'color':'#224e83' if bb and len(route_ids)==1 else '#c00808','width':7 if bb and len(route_ids)==1 else 6})
    extension['map']['positions']={s:positions[s] for s in extension['map']['positions']}
    extension['map']['segments']=segments
    extension['map']['routePaths']={r['id']:' '.join(s['path'] for s in segments if r['id'] in s['routeIds']) for r in extension['routes']}
    allpoints=list({**base['map']['positions'],**extension['map']['positions']}.values())
    x=min(90,min(p['x'] for p in allpoints)-70);y=min(310,min(p['y'] for p in allpoints)-70)
    extension['map']['tramViewBox']=[x,y,max(2590,max(p['x'] for p in allpoints)+70)-x,max(2245,max(p['y'] for p in allpoints)+70)-y]
    print(f'Schematized {len(chains)} corridors, {len(segments)} shared segments')

if __name__=='__main__':
    import json,pathlib
    root=pathlib.Path(__file__).resolve().parents[1]
    file=root/'src/data/extensions/vienna-trams.json'
    base=json.loads((root/'src/data/networks/vienna.json').read_text());extension=json.loads(file.read_text())
    schematic_trams(base,extension)
    file.write_text(json.dumps(extension,ensure_ascii=False,indent=2)+'\n')
