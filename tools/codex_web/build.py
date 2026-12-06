import json, re, base64, io, sys
from PIL import Image
sys.path.insert(0,'/home/claude/haidou-helper')
import os; os.environ["HOME"]="/home/claude/work/home"
import haidou_helper as H
sys.path.insert(0,'/home/claude/codex'); import wiki; WK=wiki.load()
AH='/home/claude/aramhex-data/patches/16.23/normal/'
champ=json.load(open('champ_zh_MY.json')); VER=champ['version']; C=champ['data']
items=json.load(open('item_zh_MY.json'))['data']; summ=json.load(open('summ_zh_MY.json'))['data']
spell_name={v['key']:v['name'] for v in summ.values()}
heroes=json.load(open(AH+'heroes.json')); ha=json.load(open(AH+'hero_augments.json')); augs=json.load(open(AH+'augments.json'))
cores=json.load(open(AH+'core_builds.json')); hsp=json.load(open(AH+'hero_spells.json')); hir=json.load(open(AH+'hero_item_recommendations.json'))
latest=json.load(open('/home/claude/aramhex-data/latest.json'))
RAR={"prismatic":2,"gold":1,"silver":0}
def clean(s):
    s=re.sub(r'<br\s*/?>',' ',s or ''); s=re.sub(r'<[^>]+>','',s); s=re.sub(r'\{\{[^}]*\}\}','?',s)
    return re.sub(r'\s+',' ',s).strip()
def item_nm(i):
    i=str(i); it=items.get(i) or (items.get(str(int(i)%10000)) if i.isdigit() and int(i)>=100000 else None)
    return it['name'] if it else None
def is_boot(i):
    it=items.get(str(i)); return bool(it and 'Boots' in it.get('tags',[]) and it.get('gold',{}).get('total',0)>=900)
def shrink(w,n,base,k=2000): return base+(w-base)*n/(n+k)
icon={}
for cid in C:
    im=Image.open(f'icons/{cid}.png').convert('RGB').resize((64,64),Image.LANCZOS)
    b=io.BytesIO(); im.save(b,'WEBP',quality=70); icon[cid]='data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
TAG={"Fighter":"战士","Tank":"坦克","Mage":"法师","Assassin":"刺客","Marksman":"射手","Support":"辅助"}
out=[]
for cid,c in C.items():
    key=c['key']; h=heroes.get(key) or {}
    base=h.get('win_rate',0.5); n=h.get('games',0)
    kit=[{"k":"被动","n":c['passive']['name'],"d":clean(c['passive']['description'])}]
    for k,sp in zip("QWER",c['spells']):
        kit.append({"k":k,"n":sp['name'],"d":clean(sp['description']),"cd":sp.get('cooldownBurn',''),"cost":clean(sp.get('costBurn','')) if sp.get('costType','').find('法力')>=0 or 'Mana' in sp.get('costType','') else ''})
    wd=wiki.build(cid,WK) or {'ab':{},'mod':{}}
    for a in kit:
        x=wd['ab'].get(a['k'])
        if x: a['x']=x
    combos=[];style=''
    if cid in H.COMBOS:
        cb,style=H.COMBOS[cid]
        nm={k:s['n'] for k,s in zip("QWER",kit[1:])}
        for keys,note in cb[:3]:
            seq=[x.strip() for x in keys.split('>')]
            combos.append({"keys":seq,"names":[nm.get(x[:1],'') if x[:1] in nm and len(x)<=2 else '' for x in seq],"note":note})
    # spells
    sp=[(k,v['games'],v['win_rate']) for k,v in (hsp.get(key) or {}).items()]
    spells=[]
    if sp:
        pop=max(sp,key=lambda x:x[1]); cand=[x for x in sp if x[1]>=2000]
        best=max(cand,key=lambda x:shrink(x[2],x[1],base)) if cand else pop
        pick=best if shrink(best[2],best[1],base)-shrink(pop[2],pop[1],base)>=0.005 else pop
        spells=[spell_name.get(x,x) for x in pick[0].split('+')]
    # cores
    cs=[]
    for r in sorted(cores.get(key) or [],key=lambda r:-shrink(r['win'],r['games'],base)):
        nms=[item_nm(i) for i in r['items']]
        if None in nms: continue
        cs.append({"items":nms,"wr":round(r['win'],4),"g":r['games']})
    pop=sorted([(v['games'],i,v) for i,v in (hir.get(key) or {}).items() if item_nm(i)],reverse=True)[:8]
    tot=max([g for g,_,_ in pop] or [1])
    bt=[{"n":item_nm(i),"wr":round(v['win_rate'],4),"g":v['games']} for g,i,v in pop]
    # augments
    rows=[]
    for aid,v in (ha.get(key) or {}).items():
        a=augs.get(aid)
        if not a or v['games']<1000: continue
        d=shrink(v['win_rate'],v['games'],base)-base
        rows.append((d,a['name'],RAR.get(a.get('rarity'),0),v['games']))
    rows.sort(reverse=True)
    ag={r:[[nm,round(d,4),g] for d,nm,rr,g in rows if rr==r and d>0][:6] for r in (2,1,0)}
    avoid=[[nm,round(d,4),g] for d,nm,rr,g in rows[::-1][:4] if d<-0.01]
    out.append({"id":cid,"name":c['name'],"title":c['title'],"tags":[TAG.get(t,t) for t in c['tags']],"wr":round(base,4),"g":n,
                "icon":icon[cid],"kit":kit,"combos":combos,"style":style,"spells":spells,"cores":cs[:3],"boots":bt,"augs":ag,"avoid":avoid,"mod":wd['mod']})
out.sort(key=lambda x:-x['wr'])
for i,x in enumerate(out): x['rank']=i+1
meta={"wiki":WK[0]['generatedAt'][:10],"ver":VER,"ah_patch":latest['patch'],"ah_games":latest['matches'],"ah_window":latest['window']['start'][:10]+" – "+latest['window']['end_exclusive'][:10]}
with open('data.json','w',encoding='utf-8') as f:
    f.write('[\n'+json.dumps({"meta":meta},ensure_ascii=False)+',\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in out)+'\n]\n')
print(len(out), os.path.getsize('data.json'), meta)
print(json.dumps({k:v for k,v in out[0].items() if k!='icon'},ensure_ascii=False)[:1500])
miss=[x['id'] for x in out if not x['combos']]; print("no combos",len(miss),miss[:10])
print("no spells",[x['id'] for x in out if not x['spells']][:5],"no cores",[x['id'] for x in out if not x['cores']][:8])

# ---------- 图标：做成三张拼图（技能 / 装备 / 增幅），页面用 CSS 位置取图 ----------
import math
def sheet(paths, cell, out, cols=None):
    paths=[p for p in paths if os.path.exists(p)]
    cols=cols or math.ceil(math.sqrt(len(paths)))
    rows=math.ceil(len(paths)/cols)
    img=Image.new('RGB',(cols*cell,rows*cell),(16,24,34))
    pos={}
    for i,p in enumerate(paths):
        im=Image.open(p).convert('RGBA').resize((cell,cell),Image.LANCZOS)
        bg=Image.new('RGBA',im.size,(17,26,38,255)); im=Image.alpha_composite(bg,im).convert('RGB')
        x,y=(i%cols)*cell,(i//cols)*cell; img.paste(im,(x,y)); pos[p]=i
    img.save(out,'WEBP',quality=62,method=6)
    return pos,cols,rows
sp_paths=[f"spell_icons/{x['id']}_{k}.png" for x in out for k in "PQWER"]
sp_pos,sp_cols,sp_rows=sheet(sp_paths,64,'spells.webp')
byname={}
for i,v in items.items(): byname.setdefault(v['name'],i)
it_paths=sorted({f"item_icons/{byname[n]}.png" for x in out for n in [m for b in x['cores'] for m in b['items']]+[b['n'] for b in x['boots']] if n in byname})
it_pos,it_cols,it_rows=sheet(it_paths,64,'items.webp')
au_paths=[f"aug_icons/{a}.webp" for a in augs]
au_pos,au_cols,au_rows=sheet(au_paths,64,'augs.webp')
aug_id={v['name']:k for k,v in augs.items()}
for x in out:
    for k,a in zip("PQWER",x['kit']):
        a['i']=sp_pos.get(f"spell_icons/{x['id']}_{k}.png",-1)
for x in out:
    def ii(n): return it_pos.get(f"item_icons/{byname.get(n)}.png",-1)
    for b in x['cores']: b['ic']=[ii(n) for n in b['items']]
    for b in x['boots']: b['i']=ii(b['n'])
    for r in x['augs']:
        for a in x['augs'][r]: a.append(au_pos.get(f"aug_icons/{aug_id.get(a[0])}.webp",-1))
    for a in x['avoid']: a.append(au_pos.get(f"aug_icons/{aug_id.get(a[0])}.webp",-1))
meta['sheets']={"spells":[sp_cols,sp_rows],"items":[it_cols,it_rows],"augs":[au_cols,au_rows]}
with open('data.json','w',encoding='utf-8') as f:
    f.write('[\n'+json.dumps({"meta":meta},ensure_ascii=False)+',\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in out)+'\n]\n')
print("sheets",meta['sheets'],[ (p,os.path.getsize(p)) for p in ('spells.webp','items.webp','augs.webp','data.json')])
print("missing icons: spells",sum(1 for x in out for a in x['kit'] if a['i']<0),"items",sum(1 for x in out for b in x['cores'] for i in b['ic'] if i<0),"augs",sum(1 for x in out for r in x['augs'] for a in x['augs'][r] if a[3]<0))

# ---------- 详细介绍：装备、增幅（技能的已经在 kit 里） ----------
import sqlite3
db=sqlite3.connect('/tmp/lol-aram-mayhem/data/16.22.1/lol.db')
wiki=json.load(open('/tmp/DeepARAM/data/wiki/mayhem_augments.json'))
zdesc={z:(d,e) for z,e,d in db.execute('select name_zh,name_en,desc_zh from augments')}
NEW={"坚不可破":("Fortified","获得 20 点护甲，然后你的额外护甲提高 25%。"),
     "秘术卫士":("Mystic Guard","获得 20 点魔法抗性，然后你的额外魔法抗性提高 25%。"),
     "史莱姆时间":("Slime Time","每隔几秒自动在身边释放一团史莱姆，对附近敌人造成魔法伤害（按目标最大生命值的百分比）。命中英雄时会在附近留下一团黏液，你走过去可以回血，敌人走过去会把它破坏。"),
     "超坚定风采":("Steadfaster Presence","获得 20% 韧性，额外护甲和额外魔法抗性提高 16%。生命值低于 40% 时，这些加成翻倍（40% 韧性、32%）。")}
def zclean(s):
    s=re.sub(r'\{\{[^}]*\}\}','',s or ''); s=re.sub(r'%i:[^%]*%','',s); s=re.sub(r'@[^@]+@%?','若干',s); s=s.replace('（数值）','若干').replace('；；','\n').replace('；','\n')
    return re.sub(r'[ \t]+',' ',s).strip()
used_aug={a[0] for x in out for r in x['augs'] for a in x['augs'][r]}|{a[0] for x in out for a in x['avoid']}
AUG={}
for n in used_aug:
    if n in NEW: en,zh=NEW[n]
    else:
        zh,en=zdesc.get(n,('',''));zh=zclean(zh)
    a=augs.get(aug_id.get(n),{})
    AUG[n]={"r":RAR.get(a.get('rarity'),0),"d":zh,"en":wiki.get(en,''),"enn":en}
def iclean(s):
    s=re.sub(r'<br\s*/?>','\n',s or ''); s=re.sub(r'</(stats|passive|active|mainText)>','\n',s)
    s=re.sub(r'<[^>]+>','',s); s=re.sub(r'\n\s*\n+','\n',s)
    return '\n'.join(l.strip() for l in s.split('\n') if l.strip())
ITEM={}
for n in {m for x in out for b in x['cores'] for m in b['items']}|{b['n'] for x in out for b in x['boots']}:
    i=byname.get(n)
    if not i: continue
    v=items[i]; ITEM[n]={"g":v.get('gold',{}).get('total',0),"pt":v.get('plaintext',''),"d":iclean(v.get('description',''))}
for x in out:
    for k,a in zip("PQWER",x['kit']):
        if k!="P":
            sp=C[x['id']]['spells']["QWER".index(k)]
            rg=sp.get('rangeBurn','')
            a['rg']='' if rg in ('','0','self','25000') else rg
meta['n_aug_desc']=sum(1 for v in AUG.values() if v['d']); meta['n_aug']=len(AUG)
rows=[{"meta":meta},{"items":ITEM,"augs":AUG}]+out
with open('data.json','w',encoding='utf-8') as f:
    f.write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in rows)+'\n]\n')
print("details: items",len(ITEM),"augs",len(AUG),"aug zh",meta['n_aug_desc'],"aug en",sum(1 for v in AUG.values() if v['en']), os.path.getsize('data.json'))
print([ (k,v) for k,v in list(AUG.items())[:2]]); print(list(ITEM.items())[0])

# ---------- 选择理由 ----------
import importlib, reasons; importlib.reload(reasons)
for x in out:
    c=C[x['id']]; p=reasons.champ_profile(c); base=x['wr']
    p['items']={n for bb in x['cores'] for n in bb['items']}|{bb['n'] for bb in x['boots']}
    why={"core":[],"item":{},"aug":{}}
    for b in x['cores']:
        why["core"].append(reasons.core_reason(p,b['items'],items,byname,b['wr'],b['g'],base))
    for b in x['boots']:
        it=items.get(byname.get(b['n']),{})
        why["item"][b['n']]=reasons.item_reason(p,it,b['n'],b['wr'],b['g'],base)
    for b in x['cores']:
        for n in b['items']:
            if n not in why["item"]:
                why["item"][n]=reasons.item_reason(p,items.get(byname.get(n),{}),n)
    for r in x['augs']:
        for a in x['augs'][r]:
            d=AUG.get(a[0],{}); why["aug"][a[0]]=reasons.aug_reason(p,a[0],d.get('d',''),d.get('en',''),a[1],a[2],True)
    for a in x['avoid']:
        d=AUG.get(a[0],{}); why["aug"][a[0]]=reasons.aug_reason(p,a[0],d.get('d',''),d.get('en',''),a[1],a[2],False)
    x['why']=why
rows=[{"meta":meta},{"items":ITEM,"augs":AUG}]+out
with open('data.json','w',encoding='utf-8') as f:
    f.write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in rows)+'\n]\n')
print("with reasons", os.path.getsize('data.json'))
for cid in ['Yasuo','Ahri','Sona','Malphite']:
    x=next(y for y in out if y['id']==cid); w=x['why']
    print('==',x['name']); print(' core:',w['core'][0]); 
    for k,v in list(w['item'].items())[:3]: print(' item',k,':',v)
    for k,v in list(w['aug'].items())[:4]: print(' aug',k,':',v)
    if x['avoid']: print(' avoid',x['avoid'][0][0],':',w['aug'][x['avoid'][0][0]])
generic=sum(1 for x in out for v in x['why']['aug'].values() if '效果偏通用' in v); total=sum(len(x['why']['aug']) for x in out)
print('generic aug reasons',generic,'/',total)
gi=sum(1 for x in out for v in x['why']['item'].values() if '最多人出的装备之一' in v); ti=sum(len(x['why']['item']) for x in out); print('generic item',gi,'/',ti)
