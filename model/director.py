"""Each interval is a cubic Bezier in eye, aim and vertical angle.

Repeated times are editorial cuts, not flights through masonry or distant
shorelines. Identical successive poses provide a true photographic hold.
Both the web player and the Blender camera sample the same controls.
"""

# The crossing keeps its original real-time marks while the uninterrupted
# flight along the lake has its own duration. Only the final reverse angle cuts.
CROSSING = 62
_NORTH = (51,55,60,65,71,77,82,86,90,95,99,104,107,107,114)
_SU = tuple(t*CROSSING for t in (0,.117,.25,.25,.39,.66,.78))+_NORTH
_CUES = {
    'su': (_SU[-1], tuple(t/_SU[-1] for t in _SU)),
    'willow': (50, (0,.053,.133,.202,.278,.367,.43,.512,.573,.648,.741,.831,.922,1)),
    'lotus': (41, (0,.086,.187,.29,.394,.484,.588,.664,.748,.84,.921,1)),
    'pools': (36, (0,.116,.271,.442,.552,.69,.82,1)),
    'leifeng': (58, (0,.068,.134,.191,.235,.235,.314,.368,.368,.454,.515,.515,.623,.623,.712,.798,.891,.963,1)),
    'nanping': (48, (0,.105,.195,.29,.409,.49,.553,.594,.594,.694,.694,.83,1)),
    'moon': (43, (0,.102,.193,.288,.371,.466,.583,.676,.765,.861,.944,1)),
    'snow': (47, (0,.113,.21,.335,.477,.587,.681,.79,.895,1)),
}


def sequence(key, shots):
    duration, cues = _CUES[key]
    if len(shots) != len(cues):
        raise ValueError(f'{key} has {len(shots)} poses for {len(cues)} cues')
    values = [(*eye, *target, lens) for eye, target, lens in shots]

    def slope(i, j):
        if not i or i == len(cues)-1:
            return 0
        left, right = cues[i]-cues[i-1], cues[i+1]-cues[i]
        if not left or not right:
            return 0
        a = (values[i][j]-values[i-1][j])/left
        b = (values[i+1][j]-values[i][j])/right
        if a*b <= 0:
            return 0
        # Weighted harmonic slope: no overshoot through a branch or floor.
        return 3*(left+right)/((left+2*right)/a+(2*left+right)/b)

    def handle(i, span):
        return [round(value + slope(i,j)*span/3, 6) for j,value in enumerate(values[i])]

    intervals=[]
    for i,(a,b) in enumerate(zip(cues,cues[1:])):
        if b>a:
            intervals.append([a,b,values[i],handle(i,b-a),handle(i+1,a-b),values[i+1]])
    result = dict(duration=duration,track=intervals)
    if key=='su':
        result.update(crossing=CROSSING, reverse=_NORTH[-2]/duration)
    return result


def sample(track, t):
    for start,end,a,b,c,d in track:
        if t < end or end == 1:
            f=(t-start)/(end-start)
            k=1-f
            return [k**3*x+3*k*k*f*y+3*k*f*f*z+f**3*w for x,y,z,w in zip(a,b,c,d)]
