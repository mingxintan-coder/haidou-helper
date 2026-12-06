# 技能具体数值：来自 LoL Wiki（CC BY-SA 3.0），经 leocrapart-pixel/LolCooldown.gg 抓取的 champions.json
import json, re

SRC = '/tmp/lcd/src/lib/data/champions.json'

# 标签逐词翻译（英文词序基本是“修饰词 + 名词”，中文同序）
WORD = {
 'damage':'伤害','magic':'魔法','physical':'物理','true':'真实','mixed':'混合','bonus':'额外','total':'总',
 'maximum':'最大','max':'最大','minimum':'最小','min':'最小','speed':'速度','movement':'移动','movespeed':'移速','slow':'减速',
 'duration':'持续时间','heal':'治疗','healing':'治疗','shield':'护盾','strength':'强度','minion':'小兵','minions':'小兵',
 'monster':'野怪','monsters':'野怪','champion':'英雄','champions':'英雄','increased':'提高的','reduced':'降低的','reduction':'降低',
 'enhanced':'强化','empowered':'强化','attack':'攻击','tick':'跳','hit':'命中','non':'非','second':'秒','seconds':'秒',
 'health':'生命值','hp':'生命值','armor':'护甲','stack':'层','stacks':'层','target':'目标','additional':'附加','root':'禁锢',
 'subsequent':'后续','initial':'初始','mana':'法力','capped':'上限','cap':'上限','critical':'暴击','increase':'提高',
 'restored':'回复','restore':'回复','regenerated':'回复','disable':'控制','secondary':'次要','primary':'主要','range':'距离',
 'resistance':'抗性','resistances':'双抗','mr':'魔抗','stun':'眩晕','strike':'打击','single':'单体','shot':'射击','base':'基础',
 'modified':'修正','modifier':'修正','combined':'合计','stored':'储存','penetration':'穿透','ally':'友军','allies':'友军',
 'cooldown':'冷却','bounce':'弹射','cast':'施放','sweetspot':'甜点区','width':'宽度','distance':'距离','active':'主动',
 'passive':'被动','effect':'效果','explosion':'爆炸','percentage':'百分比','number':'数量','knock':'击飞','up':'',
 'life':'生命','steal':'偷取','size':'大小','instance':'次','first':'第一','second_':'第二','third':'第三','fourth':'第四',
 'final':'最终','refund':'返还','threshold':'阈值','dash':'冲刺','burst':'爆发','missing':'已损失','interval':'间隔',
 'flat':'固定','silence':'沉默','charm':'魅惑','fear':'恐惧','charges':'充能','wave':'波','structure':'建筑','turret':'防御塔',
 'epic':'史诗','invisibility':'隐身','self':'自身','time':'时间','missile':'飞弹','center':'中心','edge':'边缘','outer':'外圈',
 'inner':'内圈','current':'当前','energy':'能量','cost':'消耗','recharge':'充能时间','attack speed':'攻速','gold':'金币',
 'experience':'经验','lifesteal':'生命偷取','omnivamp':'全能吸血','tenacity':'韧性','vision':'视野','ad':'AD','ap':'AP',
 'magic resistance':'魔抗','movement speed':'移速','attack damage':'攻击力','ability power':'法强','on-hit':'攻击特效',
 'of':'','the':'','and':'和','with':'','at':'','to':'对','vs':'对','per':'每','from':'来自','on':'','a':'','an':'',
}
PHR = [('movement speed','movement_speed'),('attack speed','attack_speed'),('magic resistance','magic_resistance'),
       ('attack damage','attack_damage'),('ability power','ability_power'),('life steal','lifesteal'),('knock up','knockup'),
       ('knocked up','knockup'),('critical strike','critical'),('on-hit','onhit'),('second cast','second_ cast')]
WORD.update({'movement_speed':'移速','attack_speed':'攻速','magic_resistance':'魔抗','attack_damage':'攻击力','ability_power':'法强',
             'knockup':'击飞','onhit':'攻击特效'})

def zh_label(s):
    t = s.lower()
    for a, b in PHR: t = t.replace(a, b)
    t = t.replace('-', ' ')
    toks = re.findall(r"[a-z_']+|\d+|\S", t)
    # “X per Y” → “每Y X”
    if 'per' in toks:
        i = toks.index('per'); toks = ['per'] + toks[i+1:] + toks[:i]
    out = []; miss = 0
    if len(toks) > 1 and toks[0] == 'second': toks[0] = 'second_'
    for w in toks:
        w2 = w.strip("'")
        if w2.endswith("'s"): w2 = w2[:-2]
        if w2 in WORD: out.append(WORD[w2])
        elif re.fullmatch(r'\d+', w2) or not re.match('[a-z]', w2): out.append(w2)
        else: out.append(w); miss += 1
    r = ''.join(x if not re.match('[a-z]', x) else ' '+x+' ' for x in out).strip()
    r = re.sub(r'\s+', ' ', r)
    return r if miss == 0 else f'{r}（{s}）' if miss < len(toks) else s

VAL = [
 (r"\(based on level\)", '（随等级）'), (r"\(based on stacks\)", '（随层数）'), (r"based on level", '随等级'),
 (r"of (?:the )?target's maximum health", '目标最大生命值'), (r"of (?:the )?target's missing health", '目标已损失生命值'),
 (r"of (?:the )?target's current health", '目标当前生命值'), (r"of (?:the )?target's armor", '目标护甲'),
 (r"of primary target's bonus health", '主目标额外生命值'),
 (r"of (?:his|her|their|its|[A-Z][\w']*'s) bonus health", '自身额外生命值'), (r"(?:[A-Z][\w']*'s) bonus health", '自身额外生命值'),
 (r"of (?:his|her|their|its|[A-Z][\w']*'s) maximum health", '自身最大生命值'),
 (r"of (?:his|her|their|its) missing health", '自身已损失生命值'), (r"of (?:[A-Z][\w']*'s) (AP|armor)", r'自身\1'),
 (r"of (?:the )?maximum health", '最大生命值'), (r"of missing health", '已损失生命值'), (r"of missing mana", '已损失法力'),
 (r"bonus magic resistance", '额外魔抗'), (r"total magic resistance", '总魔抗'), (r"bonus armor", '额外护甲'), (r"total armor", '总护甲'),
 (r"bonus attack speed", '额外攻速'), (r"bonus movement speed", '额外移速'), (r"bonus health", '额外生命值'), (r"bonus mana", '额外法力'),
 (r"bonus AD", '额外AD'), (r"maximum health", '最大生命值'), (r"maximum mana", '最大法力'), (r"missing health", '已损失生命值'),
 (r"current health", '当前生命值'), (r"life steal", '生命偷取'), (r"\barmor\b", '护甲'), (r"\bseconds?\b", '秒'), (r"\bunits\b", '码'),
 (r"\bMana\b|\bmana\b", '法力'), (r"\bEnergy\b|\benergy\b", '能量'), (r"\bHealth\b|\bhealth\b", '生命值'), (r"\bper attack\b", '每次攻击'),
 (r"\bper second\b", '每秒'), (r"\bper\b", '每'), (r"\bCurrent\b|\bcurrent\b", '当前'), (r"\bGlobal\b", '全图'), (r"\bVaried\b", '不定'),
 (r"\bSelf\b", '自身'), (r"\bnone\b", '无'), (r"movement speed", '移速'), (r"attack speed", '攻速'), (r"\bInfinite\b", '无限'), (r"\bNo Cost\b|\bNo cost\b", '无消耗'),
]
def zh_val(s):
    for a, b in VAL: s = re.sub(a, b, s)
    return re.sub(r'\s+', ' ', s).strip()

STAT = [('cost','消耗'),('cooldown','冷却'),('static cooldown','冷却'),('recharge','充能'),('target range','施法距离'),('range','距离'),
        ('effect radius','作用半径'),('tether radius','牵引半径')]

def norm(s): return re.sub(r'[^a-z0-9]', '', s.lower())
ALIAS = {'monkeyking':'wukong','renata':'renataglasc'}

def load():
    d = json.load(open(SRC))
    by = {}
    for c in d['champions']:
        by[norm(c['name'])] = c; by[norm(c['slug'])] = c
    return d, by

def build(cid, d_by):
    d, by = d_by
    c = by.get(ALIAS.get(norm(cid), norm(cid)))
    if not c: return None
    res = {}
    for a in c['abilities']:
        k = a['slot'] if a['slot'] in 'QWER' else '被动'
        rows = []
        st = a.get('stats') or {}
        for key, zh in STAT:
            v = st.get(key)
            if v and not (key == 'static cooldown' and 'cooldown' in st) and not (key == 'range' and 'target range' in st):
                rows.append([zh, zh_val(v)])
        for r in a['leveling']:
            rows.append([zh_label(r['label']), zh_val(r['text'])])
        if rows: res.setdefault(k, []).append({'n': a['name'], 'r': rows})
    bs = c.get('baseStats') or {}
    mod = {}
    for k, zh in (('damage dealt','造成伤害'),('damage received','承受伤害'),('healing','治疗'),('shielding','护盾'),
                  ('tenacity','韧性'),('energy regen','能量回复'),('attack speed','攻速'),('ability haste','技能急速')):
        v = bs.get(k)
        if v and v not in ('+0%', '0%', 'N/A'): mod[zh] = v
    return {'ab': res, 'mod': mod, 'patch': c.get('patch', '')}

if __name__ == '__main__':
    dby = load(); import collections
    C = json.load(open('/home/claude/codex/champ_zh_MY.json'))['data'] if False else None
    labs = collections.Counter()
    for c in dby[0]['champions']:
        for a in c['abilities']:
            for r in a['leveling']: labs[r['label']] += 1
    for l, n in labs.most_common(80): print(n, l, '→', zh_label(l))
