"""Lake animals in millimetres, looking along local +X, inside the caller's rig."""
from math import cos, sin, tau
from random import Random

from mathutils import Vector
from geo import ball, group, mapped_mesh, mesh, path, strip


def _skin(plate, rings, uv):
    # Share normals across the belly seam, but not the UV coordinates.
    n = len(rings[0])
    faces, coords = [], []
    for i in range(len(rings)-1):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
            coords.extend((uv(i,j),uv(i,j+1),uv(i+1,j+1),uv(i+1,j)))
    for i,order in ((0,range(n-1,-1,-1)),(len(rings)-1,range(n))):
        faces.append(tuple(i*n+j for j in order))
        coords.extend(uv(i,j) for j in order)
    mapped_mesh('plate:wild'+plate,[p for ring in rings for p in ring],faces,coords)


def _plumage(plate, profile, n):
    # Horizontal sections (height, rump, breast, half-width). A continuous
    # throat and hindneck let the head turn without exposing a joint.
    arc = [(cos(tau*j/n),sin(tau*j/n)) for j in range(n)]
    rings = [[((front+back+(front-back)*c)*.5,w*s,z) for c,s in arc]
             for z,back,front,w in profile]
    low = profile[0][0]
    height = profile[-1][0]-low
    _skin(plate,rings,lambda i,j:(j/n,(profile[i][0]-low)/height))


def _feather(tile, root, end, half_width, normal, bow):
    # A folded vane, bowed away from the body and tapering to a rounded nib.
    a,b = Vector(root),Vector(end)
    across = Vector(normal).cross(b-a).normalized()
    out = (b-a).cross(across).normalized()
    vertices, faces, uv = [], [], []
    sections = ((0,.24),(.34,.92),(.66,1),(.88,.77),(.97,.43),(1,.09))
    for k,(t,w) in enumerate(sections):
        p = a.lerp(b,t)+out*(bow*4*t*(1-t))
        for j in (-1,0,1):
            vertices.append(p+across*(half_width*w*j)+out*(half_width*w*.19*(1-abs(j))))
        if k:
            for j in range(2):
                q = 3*(k-1)+j
                faces.append((q,q+3,q+4,q+1))
                v = (tile+.05+.45*j)/8
                u = sections[k-1][0]
                uv.extend(((u,v),(t,v),(t,v+.45/8),(u,v+.45/8)))
    mapped_mesh('plate:wildquills',vertices,faces,uv)


def _eye(x,y,z,r,iris):
    for side in (-1,1):
        def lens(color,dx,dy,dz,w,h):
            ball(color,(x+dx*r,side*(y+dy*r),z+dz*r),(w*r,h*r,w*r),10,6)
        lens('#241a19',0,0,0,1.16,.46)
        lens(iris,0,.26,0,.97,.38)
        lens('#100f11',.08,.48,.025,.69,.27)
        lens('#fff9e0',.29,.72,.34,.18,.105)


def _bill(mat, profile):
    arc = [(cos(j*tau/12),sin(j*tau/12)) for j in range(12)]
    strip(mat,[[(x,c*w,z+h*s) for c,s in arc] for x,z,w,h in profile],12,caps=True)


def _grip(number,scale):
    # The willow narrows from the crotch towards +X, and bends left/right
    # according to the bank. Keep the hallux opposed to the three front toes.
    turn = 1 if number%2 else -1
    for s in (-1,1):
        x = 11*s
        y = turn*(6 if s==1 else -1)
        z = 4 if s==1 else 1
        ankle = (x,y,z+1)
        path('#525253',[(s*8,s*13,50),(-12+s*6,s*12,31),ankle],[4.4,2.35,1.8],7)
        ball('#706760',ankle,(3.1,3.6,2),8,5)
        for d,j in ((-1,0),(1,-1),(1,0),(1,1)):
            reach = d*(34-3*abs(j))/scale
            toe = [(x+j*1.6,y,z+1),(x+j*3,y+.45*reach,z),(x+j*5,y+.83*reach,z-5),
                   (x+j*6,y+reach,z-11)]
            path('#74665e',toe,[1.65,1.49,1.18,.92],6)
            path('#30292a',[toe[-1],(x+j*6,y+reach,z-14),(x+j*6,y+.85*reach,z-18)], [.99,.66,.12],5)


def oriole(number,scale):
    with group(None,scale=.001):
        _grip(number,scale)
        _plumage('oriole',[(32,-13,3,7),(35,-30,25,20),(42,-55,41,29),
            (49,-68,51,34),(59,-72,59,38),(71,-65,64,41),(83,-53,66,40),
            (94,-37,66,37),(104,-20,65,33),(114,-3,67,29),(122,8,73,28),
            (131,14,80,30),(142,18,83,30),(151,22,82,27),(159,28,76,22),
            (165,36,68,15),(168,44,61,8),(169,49,55,3)],28)
        _eye(65,26.6,142,4.6,'#a74725')
        # Open coral bill: black gape, salmon lower mandible, curved culmen.
        gape = (1,5,2,4,1)[number-1]
        _bill('#752e29',[(73,139,11,5),(86,139,8,3),(101,141,4,1.4),(115,144,1,.45)])
        _bill('#dd8066',[(74,142,10,6),(85,144,8,5),(102,146,4.6,3.2),(112,146,2.2,1.6),(116,144,.4,.45)])
        _bill('#ba5946',[(72,135,10,4),(84,134,7,3.4),(101,138-gape,4,2),(114,143-gape,.6,.55)])
        for s in (-1,1):
            ball('#6e3a30',(85,s*7.6,145),(2,.61,.86),8,4)
            for j in range(5):
                _feather(1 if j>=3 else 0,(-39,s*(3+j*2),56-j),
                         (-171+j*j*.9,s*(3.1+5*j),9+j*1.35),6,(0,0,1),4.5-.8*j)
            # Overlapping primaries run out past the rump. Shorter golden
            # coverts leave the black flight feathers exposed below them.
            for j in range(8):
                _feather(1 if j in (4,6) else 0,(18,s*(24+j*1.6),92-j*2),
                         (-111+j*6,s*(12+j*2),43+j*1.8),8,(0,s,.28),12-j*.65)
            for row in range(3):
                for j in range(6):
                    _feather(2 if row or j>=4 else 0,(27,s*(30-j*2),87+j*3),
                             (-77+row*24+j*3,s*(29+row*5-j*2),57+row*10+j*5),
                             7.3,(0,s,.25+j*.2),12-row*2)


def _hen_wing(s):
    for j in range(6):
        _feather(4,(-129,s*(5+j*10),105),(-326+2*j*j,s*(5+j*12),142-j*4),17,(0,0,1),6)
    for j in range(9):
        _feather(3 if j<5 else 4,(33,s*(24+j*11),156-j*6),
                 (-295+13*j,s*(20+10*j),145-8*j),23,(0,s,.98-.105*j),25)
    for j in range(5):
        _feather(5 if 0<j<4 else 4,(-36,s*129,113-8*j),
                 (-207,s*(112-j*2),107-8*j),12,(0,s,.1),13)
    for layer in range(4):
        for j in range(7):
            _feather((3,4,6)[(j+layer)%3],(109-layer*38,s*(42+12*j),177-j*12),
                     (21-layer*74,s*(54+13*j-layer*2),186-15*j-layer*6),
                     19,(0,s,1.2-j*.19),20-layer*1.7)


def mallard(index,adult):
    with group(None,scale=.001):
        if adult:
            _plumage('hen',[(-67,-41,72,44),(-54,-122,148,87),(-19,-201,202,122),
                (21,-238,238,138),(55,-258,253,141),(89,-266,259,135),
                (125,-259,259,123),(150,-210,254,111),(173,-147,248,93),
                (188,-65,242,77),(198,51,239,65),(210,111,236,56),
                (230,135,238,51),(250,142,262,54),(270,145,286,61),
                (286,147,297,66),(304,149,298,67),(319,154,292,64),
                (337,165,282,55),(351,178,269,43),(361,194,253,28),(366,215,234,9)],30)
            _eye(240,64,304,9,'#67422c')
            _bill('#bd783d',[(264,273,36,13),(295,264,30,9),(334,254,29,7),
                              (373,248,32,6),(389,249,17,4),(393,250,4,1)])
            _bill('#484040',[(270,283,33,18),(295,280,28,15),(330,266,28,10),
                              (366,260,32,8),(386,256,24,6),(394,254,7,2)])
            for s in (-1,1):
                ball('#271f20',(314,19*s,281),(7,4,2.5),9,5)
                _hen_wing(s)
        else:
            _plumage('chick',[(-32,-16,32,19),(-22,-63,71,40),(0,-95,97,54),
                (20,-108,105,57),(39,-111,108,55),(55,-96,106,50),(67,-68,101,44),
                (76,-42,98,36),(82,7,96,30),(89,39,96,26),(98,41,108,30),
                (110,35,117,37),(125,33,118,40),(138,36,113,37),
                (150,45,104,30),(158,57,93,18),(161,69,83,7)],22)
            _eye(90,37.5,125,5.25,'#5e4632')
            _bill('#9c7658',[(102,111,16,6),(125,102,13,4),(145,98,13,3),(154,98,4,1)])
            _bill('#4f4844',[(103,115,16,8),(120,111,12,6),(144,103,14,4),(155,101,4,2)])
            rng = Random(index)
            for s in (-1,1):
                ball('#292426',(127,s*8,112),(3,2,1.6),7,4)
                for j in range(4):
                    _feather(7,(-65,8*j*s,42),(-133+4*j,j*9*s,51-j*3),9,(0,0,1),3)
                for j in range(12):
                    x = rng.uniform(-41,16)
                    z = rng.uniform(31,57)
                    _feather(7,(x,48*s,z),(x-30,s*(53-(z-32)*.35),z-7),4.5,(0,s,.35),4)


def _fan(mat,root,edge):
    # Scalloped trailing membrane with raised fin rays.
    mesh(mat,[root,*edge],[(0,j,j+1) for j in range(1,len(edge))],True)
    for tip in edge[::2]:
        path('#edaa60',[root,tip],[1.35,.32],4)


def carp(index,morph):
    with group(None,scale=.001):
        tile = 5 if index%7==0 else morph
        color = ('#bf3e1c','#ef631e','#db6030','#e59832','#8b331c','#e2be92')[tile]
        depth = .89+.065*(index%4)
        profile = [(-180,0,10,20),(-148,1,19,28),(-110,1,32,42),(-65,2,46,61),
                   (-21,4,57,76),(27,5,63,83),(64,5,62,81),(96,3,59,73),
                   (122,0,53,62),(145,-2,49,54),(165,-5,43,45),(188,-10,33,32),
                   (205,-16,22,19),(217,-17,13,10)]
        n = 20
        arc = [(sin(tau*j/n),-cos(tau*j/n)) for j in range(n)]
        rings = [[(x,w*s,z+h*c*depth) for s,c in arc] for x,z,w,h in profile]
        _skin('carp',rings,lambda i,j:((profile[i][0]+180)/397,(tile+.015+.97*j/n)/6))
        _eye(164,40,10,7.2,'#d7b05d')
        ball('#6d3326',(217,0,-17),(3,12,6),10,5)
        lip = [(218,14*cos(j*tau/12),-17+7*sin(j*tau/12)) for j in range(13)]
        path('#ec9a69',lip,2.4,5)
        for s in (-1,1):
            path('#d99154',[(207,17*s,-15),(200,27*s,-24),(175,39*s,-32)],[1.9,1.25,.35],5)
            _fan(color,(107,52*s,-9),[(78,68*s,2),(64,91*s,-4),(33,118*s,-9),
                 (21,120*s,-12),(9,115*s,-17),(12,104*s,-23),(24,81*s,-31),(53,52*s,-36)])
            _fan(color,(-12,33*s,-47),[(-61,34*s,-52),(-89,47*s,-61),(-70,62*s,-67),(-35,53*s,-64)])
        bend = 12*sin(index*2.4)
        tail = [(-165,0,19),(-222,bend*.4,65),(-284,bend,86),(-270,bend,59),
                (-245,bend*.8,29),(-229,bend*.7,11),(-223,bend*.6,0),(-230,bend*.7,-13),
                (-246,bend*.8,-32),(-262,bend,-55),(-275,bend,-76),(-209,bend*.35,-52),(-165,0,-19)]
        _fan(color,(-156,0,0),tail)
        _fan(color,(27,0,69*depth),[(77,0,68*depth),(57,3,101*depth),(43,6,115*depth),
             (29,7,105*depth),(-3,9,98*depth),(-35,9,89*depth),(-68,6,75*depth),
             (-102,5,61*depth),(-125,3,46*depth),(-90,0,36*depth)])
