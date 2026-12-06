# 给每个英雄的推荐装备和增幅写「为什么」：
# 先把英雄拆成画像（伤害类型、远近程、定位、技能里有什么：治疗 / 护盾 / 位移 / 控制 / 普攻强化…），
# 再把装备和增幅拆成效果类型，两边对上的写成理由，最后补一句数据。
import re

KW = {   # 英雄技能里的概念 → 关键词（马来西亚中文的技能说明）
    "heal": r"治疗|回复.{0,6}生命|恢复.{0,6}生命|吸血",
    "shield": r"护盾",
    "dash": r"冲刺|突进|跃|跳向|跳到|闪烁|瞬间移动|位移|冲向",
    "cc": r"晕眩|击飞|缓速|减速|定身|魅惑|嘲讽|恐惧|沉默|禁锢|拉向|拉回|击退|滞空|压制|束缚|变形",
    "onhit": r"普攻|攻击时|下一次攻击|攻击会",
    "aoe": r"范围|周围|附近的敌人|所有敌人|区域",
    "dot": r"每秒|持续造成|灼烧|中毒",
    "stack": r"叠加|层数|永久",
    "summon": r"召唤|宠物|分身",
    "stealth": r"隐形|隐身|伪装",
    "execute": r"斩杀|已损失生命|生命值越低|处决",
}


def champ_profile(c):
    info, st = c["info"], c["stats"]
    tags = c["tags"]
    ap = info["magic"] >= info["attack"] + 2 or ("Mage" in tags and info["magic"] >= info["attack"])
    ad = info["attack"] >= info["magic"] + 2 or ("Marksman" in tags)
    dmg = "AP" if ap and not ad else "AD" if ad and not ap else ("AP" if info["magic"] > info["attack"] else "AD")
    ranged = st["attackrange"] >= 300
    role = ("tank" if "Tank" in tags and info["defense"] >= 6 else
            "adc" if "Marksman" in tags else
            "assassin" if "Assassin" in tags and not ("Fighter" in tags and info["defense"] >= 5) else
            "support" if "Support" in tags else
            "mage" if "Mage" in tags else "fighter")
    skills = [("被动", c["passive"]["name"], c["passive"]["description"])] + \
        [(k, s["name"], s["description"]) for k, s in zip("QWER", c["spells"])]
    has = {}
    for concept, rx in KW.items():
        hit = [(k, n) for k, n, d in skills if re.search(rx, d or "")]
        if hit:
            has[concept] = hit
    mana = c.get("partype") in ("魔力", "法力", "Mana")
    return {"names": {k: n for k, n, _ in skills}, "dmg": dmg, "ranged": ranged, "role": role, "has": has, "mana": mana, "name": c["name"],
            "tags": tags, "def": info["defense"]}


ROLE_ZH = {"tank": "坦克", "adc": "射手", "assassin": "刺客", "support": "辅助", "mage": "法师", "fighter": "战士"}


def sk(p, concept, n=1):
    """技能举例：「Q「幻玉」」"""
    hit = p["has"].get(concept) or []
    return "、".join("{0}「{1}」".format(k, nm) for k, nm in hit[:n])


# ---------------- 装备 ----------------
def item_profile(it):
    raw = it.get("description", "")
    tags = set(it.get("tags", []))
    st = it.get("stats", {})
    passives = re.findall(r"<passive>(.*?)</passive>", raw) + re.findall(r"<active>(.*?)</active>", raw)
    passives = [re.sub(r"<[^>]+>", "", x).strip() for x in passives if x.strip()]
    text = re.sub(r"<[^>]+>", " ", raw)
    return {"tags": tags, "stats": st, "passives": passives[:2], "text": text}


def item_reason(p, it, name, wr=None, g=None, base=None):
    ip = item_profile(it)
    t, txt = ip["tags"], ip["text"]
    pts = []
    nm = p["name"]
    if "SpellDamage" in t and p["dmg"] == "AP":
        pts.append("给法术强度，{0}的伤害主要来自技能".format(nm) + ("（{0}）".format(sk(p, "aoe")) if p["has"].get("aoe") else ""))
    if "CriticalStrike" in t and p["dmg"] == "AD":
        pts.append("给暴击，{0}".format("普攻是主要输出" if p["role"] in ("adc",) or p["has"].get("onhit") else "暴击能放大普攻和部分技能伤害"))
    if "AttackSpeed" in t and (p["role"] in ("adc", "fighter") or p["has"].get("onhit")):
        pts.append("给攻速" + ("，配合{0}的普攻强化打得更快".format(sk(p, "onhit")) if p["has"].get("onhit") else "，普攻次数越多伤害越高"))
    if "OnHit" in t and p["has"].get("onhit"):
        pts.append("普攻特效，{0}普攻频繁触发得多".format(nm))
    if ("ArmorPenetration" in t or "穿甲" in txt) and p["dmg"] == "AD":
        pts.append("穿甲，大乱斗对面常有前排，打坦克不刮痧")
    if ("MagicPenetration" in t or "法术穿透" in txt or "法穿" in txt) and p["dmg"] == "AP":
        pts.append("法术穿透，对面堆魔抗时伤害还在")
    if ("AbilityHaste" in t or "CooldownReduction" in t) and (p["has"].get("cc") or p["has"].get("heal") or p["has"].get("shield")):
        c = "cc" if p["has"].get("cc") else "heal" if p["has"].get("heal") else "shield"
        pts.append("技能急速，让{0}更常能用".format(sk(p, c)))
    elif "AbilityHaste" in t and p["role"] in ("mage", "assassin", "fighter"):
        pts.append("技能急速，技能转得更快")
    if ({"Health", "Armor", "SpellBlock"} & t) and p["role"] in ("tank", "fighter"):
        parts = [x for x, k in (("生命", "Health"), ("护甲", "Armor"), ("魔抗", "SpellBlock")) if k in t]
        pts.append("给{0}，{1}要站在前面吃伤害".format("和".join(parts), nm))
    elif ({"Armor", "SpellBlock"} & t) and p["role"] in ("mage", "adc", "assassin", "support"):
        pts.append("带防御属性，大乱斗对面技能多，容易被先手的时候保命")
    if ({"LifeSteal", "SpellVamp"} & t) and p["role"] in ("fighter", "adc"):
        pts.append("吸血，大乱斗不能回家，靠它在线上回血")
    if "Mana" in t and p["mana"] and p["role"] in ("mage", "support", "fighter", "tank"):
        pts.append("给法力，{0}蓝耗大，大乱斗回不了家".format(nm))
    if ("护盾" in txt or "治疗" in txt) and p["role"] == "support" and ("SpellDamage" in t or "Mana" in t):
        pts.append("加强治疗和护盾，{0}保队友更有效".format(sk(p, "heal") or sk(p, "shield") or nm))
    if "Active" in t and ("金身" in txt or "凝滞" in txt or "中娅" in name):
        pts.append("主动「凝滞」能躲一波集火")
    if "NonbootsMovement" in t and p["role"] in ("assassin", "fighter", "mage"):
        pts.append("加移速，进出团战更灵活")
    if ip["passives"] and len(pts) < 3:
        pts.append("被动「{0}」".format(ip["passives"][0]))
    if not pts:
        pts.append("大乱斗里{0}最多人出的装备之一".format(nm))
    s = "；".join(pts[:3]) + "。"
    if wr is not None and base is not None and g:
        d = wr - base
        s += "数据：{0}身上胜率 {1:.1f}%（{2}），{3}。".format(
            nm, wr * 100, fmt_g(g), "比英雄平均高 {0:.1f}%".format(d * 100) if d > 0.003 else
            "比英雄平均低 {0:.1f}%".format(-d * 100) if d < -0.003 else "和英雄平均差不多")
    return s


def fmt_g(n):
    return "{0:.1f} 万局".format(n / 10000) if n >= 10000 else "{0} 局".format(n)


def core_reason(p, names, items, byname, wr, g, base):
    roles = []
    for n in names:
        it = items.get(byname.get(n), {})
        t = set(it.get("tags", []))
        r = ("法强" if "SpellDamage" in t else "暴击" if "CriticalStrike" in t else
             "攻速" if "AttackSpeed" in t else "坦度" if {"Health", "Armor", "SpellBlock"} & t else
             "攻击力" if "Damage" in t else "功能")
        roles.append(r)
    seq = "→".join("{0}（{1}）".format(n, r) for n, r in zip(names, roles))
    d = wr - base
    s = "出装顺序 {0}。".format(seq)
    tank_n = roles.count("坦度")
    if p["role"] in ("tank", "fighter") and tank_n >= 1 and tank_n < 3:
        s += "伤害和坦度混着出，既能进场又不会被秒。"
    elif tank_n == 0 and p["role"] in ("adc", "mage", "assassin"):
        s += "三件都是输出，前期就把伤害堆起来，靠站位保命。"
    elif tank_n >= 2:
        s += "以坦度为主，负责吃伤害和开团。"
    s += "这套组合胜率 {0:.1f}%（{1}），{2}。".format(wr * 100, fmt_g(g),
          "比{0}平均高 {1:.1f}%".format(p["name"], d * 100) if d > 0 else "和平均差不多")
    return s


# ---------------- 增幅 ----------------
AKW = [   # (概念, 中文关键词, 英文关键词)
    ("ability", r"【\{\{SpellName\}\}】|技能会|技能命中|技能造成|施放技能|技能伤害", r"\babilit(y|ies)\b(?! power| haste)"),
    ("ult", r"终极技能|大招", r"\bultimate\b"),
    ("onhit", r"普攻|攻击时|每次攻击|攻击命中", r"basic attack|on-hit"),
    ("crit", r"暴击", r"critical"),
    ("as", r"攻击速度|攻速", r"attack speed"),
    ("ap", r"法术强度|法强", r"ability power"),
    ("ad", r"攻击力|物理攻击", r"attack damage|\bAD\b"),
    ("tank", r"生命值|护甲|魔法抗性|魔抗|韧性", r"bonus health|bonus armor|magic resist|tenacity|gain \d+ (bonus )?(armor|health)"),
    ("hs", r"治疗和护盾|护盾|治疗", r"heal|shield"),
    ("haste", r"技能急速|冷却", r"ability haste|cooldown"),
    ("ms", r"移动速度|移速", r"movement speed"),
    ("dash", r"冲刺|位移", r"\bdash"),
    ("summ", r"召唤师技能", r"summoner spell"),
    ("execute", r"斩杀|生命值低于", r"execute|below \d+% (maximum )?health"),
    ("quest", r"任务", r"\bquest\b"),
    ("kills", r"击杀|参与击杀", r"takedown"),
    ("aoe", r"范围|附近敌人|周围", r"\barea\b|nearby enem|radius"),
    ("cc", r"定身|晕眩|减速|缓速|击飞", r"\bstun|\bslow|immobiliz|knock"),
]


def aug_concepts(zh, en):
    """有英文原文（数值完整、用词固定）就只看英文；没有才看中文"""
    out = []
    en = re.sub(r"\([^()]*\)", "", en or "")            # 去掉括号里的加成系数（+ 100% AP 之类），只看效果本身
    en = re.sub(r"\([^()]*\)", "", en)
    for c, rz, re_ in AKW:
        if (re.search(re_, en, re.I) if en.strip() else re.search(rz, zh or "")):
            out.append(c)
    return out


def aug_reason(p, name, zh, en, d, g, good=True):
    cs = aug_concepts(zh, en)
    nm = p["name"]
    pts = []
    if "ability" in cs and "onhit" in cs and re.search(r"after (casting|using) an ability|next basic attack", re.sub(r"\([^()]*\)", "", en or ""), re.I):
        q = sk(p, "onhit") or sk(p, "dash") or ""
        pts.append("放完技能强化下一次普攻：{0}技能和平 A 本来就穿插着打{1}，触发很勤".format(nm, "（例：" + q + "）" if q else ""))
        cs = [c for c in cs if c not in ("ability", "onhit")]
    for c in cs:
        if c == "ap" and p["dmg"] == "AP":
            pts.append("给法术强度，{0}是法术伤害".format(nm))
        elif c == "ad" and p["dmg"] == "AD":
            pts.append("加攻击力，{0}吃物理成长".format(nm))
        elif c == "crit" and p["dmg"] == "AD" and p["role"] in ("adc", "fighter", "assassin"):
            pts.append("暴击相关，{0}本来就出暴击装".format(nm))
        elif c == "as" and (p["role"] == "adc" or p["has"].get("onhit")):
            pts.append("加攻速，{0}靠普攻输出".format(nm))
        elif c == "onhit" and (p["role"] == "adc" or p["has"].get("onhit")):
            pts.append("跟着普攻触发" + ("，{0}能强化普攻".format(sk(p, "onhit")) if p["has"].get("onhit") else "，射手平 A 次数多"))
        elif c == "ability" and p["role"] in ("mage", "support", "assassin", "fighter") and not (p["role"] == "adc"):
            ex = sk(p, "aoe") or sk(p, "cc") or sk(p, "dash")
            pts.append("靠技能触发" + ("，{0}的{1}技能多、放得勤".format(nm, "范围" if p["has"].get("aoe") else "控制" if p["has"].get("cc") else "")
                                        if ex else ""))
        elif c == "ult":
            pts.append("强化大招，{0}的 R「{1}」是关键技能".format(nm, p["names"].get("R", "")))
        elif c == "tank" and p["role"] in ("tank", "fighter"):
            pts.append("加坦度，{0}要在前排撑住".format(nm))
        elif c == "hs" and (p["has"].get("heal") or p["has"].get("shield")):
            pts.append("加强治疗 / 护盾，{0}的{1}收益直接变大".format(nm, sk(p, "heal") or sk(p, "shield")))
        elif c == "haste" and (p["has"].get("cc") or p["role"] in ("mage", "support", "tank")):
            pts.append("减冷却，{0}能更常用".format(sk(p, "cc") or "技能"))
        elif c == "dash" and p["has"].get("dash"):
            pts.append("跟位移有关，{0}本来就有{1}".format(nm, sk(p, "dash")))
        elif c == "cc" and p["has"].get("cc"):
            pts.append("跟控制配合，{0}有{1}".format(nm, sk(p, "cc")))
        elif c == "execute" and p["role"] in ("assassin", "fighter", "adc"):
            pts.append("收残血，{0}擅长补刀收割".format(nm))
        elif c == "aoe" and p["has"].get("aoe"):
            pts.append("范围效果，{0}团战技能本来就打一片".format(nm))
        elif c == "ms" and p["role"] in ("assassin", "fighter", "adc"):
            pts.append("加移速，进场和拉扯都更好")
        elif c == "summ":
            pts.append("多一个召唤师技能 / 强化召唤师技能，任何英雄都有用")
        elif c == "quest":
            req = re.findall(r"持有(.+?)(?:[。，,\n]|$)", zh or "")
            need = [x.strip() for x in re.split(r"和|、|与", req[0]) if x.strip()] if req else []
            own = p.get("items", set())
            mine = [x for x in need if any(o in x or x in o for o in own)]
            if need and len(mine) == len(need):
                pts.append("任务要你出{0}，正好都是{1}常出的装备，顺手就能完成".format("和".join(need), nm))
            elif need:
                pts.append("任务要你出{0}{1}".format("和".join(need), "，其中{0}是{1}常出的".format("、".join(mine), nm) if mine else ""))
            else:
                pts.append("任务型：完成后奖励很大")
        elif c == "kills" and p["role"] in ("assassin", "fighter"):
            pts.append("吃击杀，{0}容易拿人头".format(nm))
        if len(pts) >= 2:
            break
    pts = [x for x in pts if x]
    if good:
        if not pts:
            first = re.split(r"[。\n]", re.sub(r"【\{\{SpellName\}\}】", "某个", zh or ""))[0].strip()
            pts.append(("效果：{0}。".format(first[:40]) if first else "") + "不挑英雄的通用效果，{0}拿它表现好".format(nm))
        s = "；".join(pts) + "。数据：{0}拿它比平均胜率高 {1:.1f}%（{2}）。".format(nm, d * 100, fmt_g(g))
    else:
        bad = []
        if "ap" in cs and p["dmg"] == "AD":
            bad.append("加法强，但{0}打物理伤害，用不上".format(nm))
        if "ad" in cs and p["dmg"] == "AP":
            bad.append("加攻击力，但{0}打法术伤害".format(nm))
        if ("onhit" in cs or "as" in cs or "crit" in cs) and p["role"] in ("mage", "support", "tank") and not p["has"].get("onhit"):
            bad.append("靠普攻 / 攻速，{0}很少平 A".format(nm))
        if "hs" in cs and not (p["has"].get("heal") or p["has"].get("shield")) and p["role"] != "support":
            bad.append("加强治疗护盾，{0}自己几乎没有".format(nm))
        if "quest" in cs:
            bad.append("任务型，要出的装备{0}不常出，常常做不完".format(p["name"]))
        if not bad:
            bad.append("效果跟{0}的打法不太搭，同一轮选别的更好".format(nm))
        s = "；".join(bad[:2]) + "。数据：{0}拿它比平均胜率低 {1:.1f}%（{2}）。".format(nm, -d * 100, fmt_g(g))
    return s
