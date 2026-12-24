"""Keep added schematic symbols apart, without moving reference U/S stations."""
import math

def space_stops(base, extension):
    positions = {**base['map']['positions'], **extension['map']['positions']}
    movable = {s['id'] for s in extension['stops']}
    original = {sid: dict(positions[sid]) for sid in movable}
    ids = sorted(positions)
    for _ in range(160):
        moved = 0
        # Spatial buckets avoid a quadratic scan of the full network.
        buckets = {}
        for sid in ids:
            p = positions[sid]; cell = (int(p['x']//45), int(p['y']//45))
            for dx in [-1,0,1]:
                for dy in [-1,0,1]:
                    for other in buckets.get((cell[0]+dx,cell[1]+dy),[]):
                        if sid not in movable and other not in movable: continue
                        q=positions[other]; vx=p['x']-q['x']; vy=p['y']-q['y']; d=math.hypot(vx,vy)
                        gap=25 if sid in movable and other in movable else 37
                        if d>=gap:continue
                        if d<0.001: vx,vy,d=1,0,1
                        shift=(gap-d)*0.52; ux,uy=vx/d,vy/d
                        if sid in movable:
                            p['x']+=ux*shift; p['y']+=uy*shift
                        if other in movable:
                            q['x']-=ux*shift; q['y']-=uy*shift
                        moved=max(moved,shift)
            buckets.setdefault(cell,[]).append(sid)
        if moved<0.01:break
    for sid in movable:
        positions[sid]={k:round(v,3) for k,v in positions[sid].items()}
        extension['map']['positions'][sid]=positions[sid]
    # Regenerate paths after moving symbols, maintaining their route topology.
    segments={}
    for route in extension['routes']:
        for pat in route['patterns']:
            for s1,s2 in zip(pat['stopIds'],pat['stopIds'][1:]):
                if s1==s2:continue
                pair=tuple(sorted([s1,s2])); key=pair+(route['name']=='BB',)
                p,q=[positions[s] for s in pair]
                if key not in segments:
                    segments[key]={'id':'tram-'+str(len(segments)),'path':f"M{p['x']} {p['y']} L{q['x']} {q['y']}",'routeIds':[], 'color':route['color'],'width':7 if route['name']=='BB' else 5}
                if route['id'] not in segments[key]['routeIds']: segments[key]['routeIds'].append(route['id'])
    extension['map']['segments']=list(segments.values())
    extension['map']['routePaths']={r['id']:' '.join(s['path'] for s in segments.values() if r['id'] in s['routeIds']) for r in extension['routes']}
    maxmove=max(math.hypot(positions[s]['x']-p['x'],positions[s]['y']-p['y']) for s,p in original.items())
    print(f'Symbol spacing: largest schematic adjustment {maxmove:.1f} units')
