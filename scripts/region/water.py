import re
KX=math.cos(math.radians(47.95))*111320
from shapely.ops import linemerge,polygonize,unary_union
_w=collections.defaultdict(list)
for e in json.load(open(S+'/region-water.json'))['elements']:
    f=lambda g:[(p['lon']*KX,-p['lat']*110574) for p in g]
    if e['type']=='way':
        m=e['tags']['name'];_w['donau' if re.search('Donau|Dunaj',m) else 'march' if re.search('March|Morava',m) else 'thaya'].append(LineString(f(e['geometry'])))
    else: _see=max(polygonize(unary_union([LineString(f(m['geometry'])) for m in e['members'] if m['role']=='outer'])),key=lambda p:p.area)
real={k:max(getattr(linemerge(v),'geoms',[linemerge(v)]),key=lambda g:g.length) for k,v in _w.items()};real['see']=LineString(_see.exterior.coords)
