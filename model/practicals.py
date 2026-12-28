"""Warm working lights. Each record: position, sRGB, radiant W, candela, throw, radius."""


def fixtures(key):
    warm, silk, bronze = 0xffbb78, 0xffdb9e, 0xfbd39b
    if key=='nanping':
        return [((-9,20.6,10.1),silk,870,78,15,1.3),
                ((-5.52,22.4,14.62),silk,820,50,12,1.66),
                ((12,-1.6,13.3),bronze,530,28,9,.85),
                ((9.6,2.79,10.3),0x95c9ec,385,17,6,.7),
                ((7.51,-2.71,12.05),0xcae9ff,495,16,8,1.24),
                *(((-9+s*5,21,8),warm,180,35,9,.46) for s in (-1,1)),
                *(((10+s*2,-.98,6.25),warm,61,12,5,.4) for s in (-1,1)),
                *(((-9+s*8,-15,6),silk,118,18,7,.48) for s in (-1,1))]
    if key=='su':
        from spring_dike import study_view, _JINSHA
        from causeways import _shots
        flame=study_view((1.045,-1.868,2.16),(0,0,0),44)[0]
        lamps=_shots(_JINSHA,[((x,-3.78,6.025),(0,0,0),0) for x in (-2.23,2.23)])
        return [(flame,0xffaf60,14,2.1,3.3,.19),*((at,silk,43,5,8,.53) for at,_,_ in lamps)]
    if key=='lotus':
        return [((x,5.542,3.376),silk,28,4.5,6,.4) for x in (-14.41,-10.89)]
    if key=='pools':
        from waters import TOWERS
        return [((x-.21,y-.63,1.11),0xffae53,9.7,.82,2.84,.24) for x,y in TOWERS]+[
                ((-3.15,-2.7,3.84),0xffdeb1,58,7.6,12,1.32),
                ((3.41,1.6,3.68),silk,46,6.5,10,1.44),
                ((.19,6.77,3.1),warm,25,4.6,8,.82)]
    if key=='leifeng':
        return [((-25,205.7,39.1),silk,353,65,13,.82),
                ((-25,208,77.6),warm,622,96,13,1.41),
                ((-24,211,31.7),warm,205,46,19,1.1),
                ((-25,208,47.9),bronze,140,26,10,.79),
                ((-25,205,61),silk,230,42,17,1.1)]
    if key=='moon':
        from calm_lake import _world
        return [(_world(-4,10.1,4.8),silk,105,19,10,.79),
                (_world(-14.71,5.34,3.34),warm,37,6.7,5,.45),
                (_world(-4,16,4.71),warm,118,21,8,.71),
                (_world(-7.7,2.85,3.78),silk,35,5.9,6,.62)]
    if key=='snow':
        return [((44,-48.37,3.92),warm,39,6,6,.57)]
    return []
