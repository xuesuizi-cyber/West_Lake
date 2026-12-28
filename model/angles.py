"""Alternate photographs made in the same world as each sequence."""
import autumn, calm_lake, causeways, jingci, oriole_garden, quyuan, snowfield, spring_dike, waters


def positions(key):
    if key=='su':
        return spring_dike.angles()+[
            ('花港观鱼','Viewing Fish at Flowery Pond',causeways.carp_shots()[-2]),
            ('双峰插云','Twin Peaks Piercing the Cloud',((-125,460,2.2),(-1117,586,61),42)),
            ('系舟映波','A skiff moored at Yingbo',causeways._shots(causeways._alignment()[0][0],[
                ((13.15,9.3,6.27),(11.6,13.52,.15),43)])[0]),
            ('临水读帖','Calligraphy by the water',spring_dike.study_view((.21,.12,2.48),(-.05,-1.64,1.96),44)),
        ]+spring_dike.landmarks()
    if key=='pools':
        return [('一元之景','The one-yuan view',waters.MONEY_SHOT),
                ('石塔燃灯','Candlelight in stone',((-1.3,-3.9,1.26),(-2.2,0,1.17),43)),
                ('小瀛洲','Xiaoyingzhou Island',((75,10,217),(-44,257,0),51))]
    if key=='leifeng':
        return [('枝间望塔','The tower through the branches',autumn.FORK),
                ('借伞','The borrowed umbrella',autumn.UMBRELLA),
                ('双投桥','Silhouettes on Shuangtou Bridge',autumn.BRIDGE),
                ('夕影亭','Under the eaves of Xiying Pavilion',autumn.EAVES),
                ('落日衔塔','The sun at the eaves',autumn.GLOW),
                ('一湖碎金','A trail of gold',autumn.LAKE),
                ('雷峰塔','Leifeng Pagoda',((-50,110,63),(-25,208,60),49)),
                ('莲灯供塔','The votive tower',((-25,202.9,37.86),(-25,208,38.24),49)),
                ('金莲穹顶','Golden lotus vault',((-25,207.72,73.99),(-25,208.12,80.35),93))]
    return {'willow':oriole_garden,'lotus':quyuan,'snow':snowfield,'moon':calm_lake,'nanping':jingci}[key].angles()
