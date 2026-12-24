"""Continuous regional corridors, with reviewed Vienna and southern junctions.

Source: VOR Bahnnetz Wien/NÖ/Burgenland, January 2026. Marker centres on
parallel printed tracks are projected onto one shared quiz corridor. Junctions
and Vienna interchange markers stay fixed; bends belong to corridors, not to
individual station pairs.
"""
import collections
import math


def regional_geometry(positions, edges, original, stops):
    ids = {s['name']: s['id'] for s in stops}
    def xy(s):
        p = positions[s]
        return [p['x'], p['y']]
    reviewed = set()
    def put(name, x, y):
        reviewed.add(ids[name])
        positions[ids[name]] = {'x': round(x, 3), 'y': round(y, 3)}

    # The poster's parallel-track capsules were associated with neighbouring
    # labels at Baden / Bad Vöslau and Leobersdorf / Sollenau. Correct the order
    # and use a single axis from Mödling to Wiener Neustadt.
    south = ['Mödling', 'Guntramsdorf Thallern', 'Gumpoldskirchen',
             'Pfaffstätten', 'Baden', 'Bad Vöslau', 'Kottingbrunn',
             'Leobersdorf', 'Sollenau', 'Felixdorf', 'Theresienfeld',
             'Wiener Neustadt Nord', 'Wiener Neustadt Hauptbahnhof']
    for i, name in enumerate(south):
        put(name, 381.459, 1688.584 + i * (2133.046 - 1688.584) / (len(south)-1))

    # Continue the city S1 axis northeast. The independently scaled regional
    # source had placed Deutsch-Wagram southeast of Süßenbrunn, doubling back.
    for i, name in enumerate(['Deutsch-Wagram', 'Helmahof', 'Strasshof', 'Silberwald', 'Gänserndorf'], 1):
        put(name, 2104.967 + i*52, 57.387 - i*13.9336)
    # Gerasdorf is shared by both regions; retain its Vienna-plan marker so the
    # regional S2 continuation meets the same station in either view.
    northeast = ['Kapellerfeld','Seyring','Obersdorf','Wolkersdorf',
                 'Ulrichskirchen','Schleinbach','Hautzendorf','Niederkreuzstetten',
                 'Neubau-Kreuzstetten','Ladendorf','Paasdorf']
    for i,name in enumerate(northeast,1):
        put(name, 2020+i*(1631.751-2020)/len(northeast),
            30+i*(-293.832-30)/len(northeast))
    for name in ['Mistelbach','Mistelbach Stadt','Siebenhirten (NÖ) Haltestelle',
                 'Hörersdorf','Frättingsdorf','Enzersdorf bei Staatz','Staatz',
                 'Kottingneusiedl','Laa/Thaya']:
        put(name,1631.751,positions[ids[name]]['y'])

    # Match the northwest direction of the city S3/S4 exit, then follow
    # the shared Stockerau axis. No excursion east of Strebersdorf.
    for name,x,y in [('Langenzersdorf',1150.165,17.166),
                     ('Bisamberg',1110.165,-22.834),
                     ('Korneuburg',1067.8,-65.199),
                     ('Leobendorf-Burg Kreuzenstein',946.165,-65.199),
                     ('Spillern',824.43,-65.199)]:
        put(name,x,y)
    # Oberweiden belongs on the outer Gänserndorf–Marchegg branch, east of
    # the R81 corridor. The two corridors meet only at Marchegg.
    put('Oberweiden',2500,122.752)

    west = ['Unterpurkersdorf', 'Purkersdorf Zentrum', 'Untertullnerbach',
            'Tullnerbach-Pressbaum', 'Pressbaum', 'Dürrwien', 'Rekawinkel',
            'Eichgraben-Altlengbach', 'Maria Anzbach', 'Neulengbach Stadt',
            'Neulengbach']
    for i,name in enumerate(west):
        put(name, -5-i*32, 800.660)
    # Join St. Pölten along the same axis instead of returning southeast.
    for i,name in enumerate(['Ollersbach','Kirchstetten','Böheimkirchen','Pottenbrunn'],1):
        put(name, -325-i*38, 800.660+i*(1018.524-800.660)/5)
    # Keep Herzogenburg Stadt on the continuous S40 diagonal toward Traismauer.
    # Its poster anchor sat level with Herzogenburg, making a short elbow before
    # the rest of the Tullnerfeld corridor continued northeast.
    put('Herzogenburg Stadt', -461.766, 479.848)
    put('Getzersdorf/Traisen', -424.806, 465.817)
    airport = ['Fischamend','Maria Ellend','Haslau an der Donau','Regelsbrunn',
               'Wildungsmauer','Petronell-Carnuntum','Bad Deutsch-Altenburg',
               'Hainburg/Donau Kulturfabrik','Hainburg/Donau Personenbhf.',
               'Hainburg/Donau Ungartor/B9','Wolfsthal']
    for i,name in enumerate(airport,1):
        put(name, 2100+i*50, 1640)

    # The Neusiedl–Pamhagen branch follows one clean southeast axis. The VOR
    # poster labels are spread around the lake; using those label positions as
    # station coordinates made the railway double back at Weiden and Gols.
    lakeside = [
        ('Neusiedl am See Bad', 2508, 1810),
        ('Weiden am See', 2568, 1845),
        ('Gols', 2628, 1880),
        ('Mönchhof-Halbturn', 2688, 1915),
        ('Frauenkirchen', 2748, 1950),
        ('St. Andrä am Zicksee', 2808, 1985),
        ('Wallern im Bgld', 2868, 2020),
        ('Pamhagen', 2928, 2055),
        ('Fertőszentmiklós pályaudvar', 2990, 2090),
    ]
    for name, x, y in lakeside:
        put(name, x, y)

    adjacency = collections.defaultdict(set)
    for a,b in edges:
        # Vienna has its own reviewed geometry; only simplify external chains.
        if a in original and b in original:
            continue
        adjacency[a].add(b)
        adjacency[b].add(a)
    anchors = {s for s, ns in adjacency.items() if len(ns) != 2 or s in original or s in reviewed}
    visited = set()
    paths = {}

    def projection(p, a, b):
        dx,dy = b[0]-a[0],b[1]-a[1]
        t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy or 1)))
        q = [a[0]+t*dx, a[1]+t*dy]
        return math.dist(p,q),t,q

    def simplify(ps):
        if len(ps) <= 2:
            return ps
        distances = [projection(p, ps[0], ps[-1])[0] for p in ps[1:-1]]
        d = max(distances)
        if d <= 14:
            return [ps[0],ps[-1]]
        i = distances.index(d)+1
        return simplify(ps[:i+1])[:-1]+simplify(ps[i:])

    def process(chain):
        source = [xy(s) for s in chain]
        poly = simplify(source)
        lengths = [0]
        for a,b in zip(poly,poly[1:]):
            lengths.append(lengths[-1]+math.dist(a,b))
        stations = []
        for sid,p in zip(chain,source):
            candidates=[]
            for i,(a,b) in enumerate(zip(poly,poly[1:])):
                d,t,q = projection(p,a,b)
                candidates.append((d,lengths[i]+t*(lengths[i+1]-lengths[i]),q))
            _, along,q = min(candidates)
            stations.append((along,q))
        # Never reorder stations or collapse a marker while straightening.
        if any(b[0]-a[0] < 8 for a,b in zip(stations,stations[1:])):
            poly=source
            lengths=[0]
            for a,b in zip(poly,poly[1:]):lengths.append(lengths[-1]+math.dist(a,b))
            stations=list(zip(lengths,source))
        for sid,(_,p) in zip(chain,stations):
            if sid not in original:
                positions[sid]={'x':round(p[0],3),'y':round(p[1],3)}
        for i,(a,b) in enumerate(zip(chain,chain[1:])):
            lo,hi=stations[i][0],stations[i+1][0]
            ps=[xy(a)]+[p for d,p in zip(lengths,poly) if lo+0.001<d<hi-0.001]+[xy(b)]
            key=tuple(sorted((a,b)))
            paths[key]=ps if key[0]==a else list(reversed(ps))

    for start in sorted(anchors):
        for nxt in sorted(adjacency[start]):
            edge=tuple(sorted((start,nxt)))
            if edge in visited:continue
            chain=[start,nxt];visited.add(edge)
            while chain[-1] not in anchors:
                follow=next(s for s in adjacency[chain[-1]] if s!=chain[-2])
                visited.add(tuple(sorted((chain[-1],follow))))
                chain.append(follow)
            process(chain)
    a,b=ids['Oberweiden'],ids['Marchegg']
    ps=[xy(a),[2580,202.752],[2580,964.807],xy(b)]
    key=tuple(sorted((a,b)))
    paths[key]=ps if key[0]==a else list(reversed(ps))
    return paths
