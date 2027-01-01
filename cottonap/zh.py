"""Local bilingual search without sending the user's installed mod list to a service."""

import re

import requests

from . import catalog, network
from .catalog import HAN, norm

# Search phrase | displayed name / alternate Chinese terms | platform slugs, mod and project IDs
TERMS = """create|机械动力/机械動力|create-mod,LF5ienPl
sodium|钠/鈉|AANobbMI
iris|光影/虹膜/鸢尾|iris-shaders,YL57xq9U
lithium|锂/鋰|gvQqBUqZ
ferritecore|铁氧体磁芯/铁氧体/内存优化|ferrite-core,uXXizFIs
modernfix|现代化修复/现代修复|nmDcB62a
entityculling|实体渲染机制优化/实体剔除/实体裁剪|NNAgCjsB
immediatelyfast|即时渲染优化/立即渲染|5ZwdcRci
dynamic fps|动态帧率/后台降帧/动态FPS|LQ3K71Q1
embeddium|铷的非官方延续/铷优化|sk9rgfiA
gpu memory leak fix|修复GPU内存泄漏/显存泄漏修复|gpumemleakfix
memory leak fix|内存泄漏修复
optifine|高清修复/高清补丁
rubidium|铷
vulkanmod|火山渲染
more culling|更多剔除
distant horizons|遥远的地平线/远景/远视距|distant-horizons,dist_horizons
badoptimizations|细节优化
noisium|噪声优化
krypton|氪
clumps|经验球聚合/经验聚合
c2me|并行区块管理引擎/多线程区块|c2me-fabric
starlight|星光
phosphor|磷
oculus|眼睛/光影加载器
fastquit|快速退出
sodium extra|钠扩展/钠附属
reeses sodium options|钠设置界面
indium|铟
servercore|服务端核心优化
fabric api|织物API/织物接口/布料API|P7dR8mSH
fabric language kotlin|织物Kotlin语言支持
kotlin for forge|Forge的Kotlin支持|kotlinforforge
architectury api|构筑/跨平台前置|architectury
cloth config|布料配置/布料配置API|cloth-config,cloth-config-api,cloth-config2
mod menu|模组菜单/模组列表
just enough items|物品管理器/物品查询/物品栏/合成表|jei,just-enough-items-jei
roughly enough items|粗略物品管理器|rei
emi|简易物品管理器/配方浏览器
jade|玉/信息显示
wthit|这是什么
appleskin|苹果皮
jei integration|物品管理器联动
controlling|键位冲突显示/按键冲突
journeymap|旅行地图/旅行地圖/旅途地图
xaero's minimap|Xaero的小地图/小地图/小地圖|xaerominimap,xaeros-minimap
xaero's world map|Xaero的世界地图/世界地图/大地图|xaeroworldmap,xaeros-world-map
waystones|传送石碑/传送石/传送碑
nature's compass|自然罗盘/群系指南针|naturescompass
explorer's compass|探险者指南针/结构罗盘|explorerscompass
corail tombstone|墓碑/珊瑚墓碑|tombstone
corpse|尸体/遗体
mouse tweaks|鼠标手势/鼠标优化
inventory profiles next|一键背包整理/背包整理
inventory sorter|物品栏整理
shulker box tooltip|潜影盒工具提示/潜影盒预览
sophisticated backpacks|精妙背包/高级背包
sophisticated storage|精妙存储
sophisticated core|精妙核心
travelers backpack|旅行者背包/旅行背包
iron chests|更多箱子/铁箱子|ironchest
lootr|战利品箱
carpet|地毯/地毯端|fabric-carpet
litematica|投影/蓝图投影
malilib|投影前置
tweakeroo|灵活放置/各种调整
minihud|迷你HUD/迷你信息显示
worldedit|创世神/世界编辑器
chunky|区块预生成/预生成区块
ftb chunks|区块管理/区块认领
ftb quests|任务/任务书
ftb teams|队伍/团队
ftb library|FTB前置库
patchouli|帕秋莉手册/帕秋莉
balm|基架/香膏
bookshelf|书架
geckolib|壁虎动画库/壁虎
curios api|饰品栏/饰品API|curios
trinkets|饰品
accessories|饰品配件
yacl|又一个配置库|yet-another-config-lib,yet_another_config_lib_v3
moonlight lib|月光库|selene,moonlight
puzzles lib|拼图库
cloth api|布料API
resourceful lib|资源库
collective|集合前置
terrablender|地形搅拌机
neoforge|新锻造
apothic attributes|神化属性
apotheosis|神化
placebo|安慰剂
farmer's delight|农夫乐事/農夫樂事/农夫|farmersdelight,farmers-delight
farmer's delight refabricated|农夫乐事再织
aquaculture|水产养殖|aquaculture2
aquaculture delight|水产乐事
delightful|乐事扩展
croptopia|作物盛景
cooking for blockheads|懒人厨房
create crafts & additions|机械动力工艺与附加/机械动力电气|createaddition,createaddition-fabric
create steam n rails|机械动力汽鸣铁道/汽鸣铁道|railways,create-steam-n-rails
create enchantment industry|机械动力附魔工业|create_enchantment_industry
create slice dice|机械动力切片与切丁/机械动力切片|sliceanddice
create big cannons|机械动力火炮|createbigcannons
create new age|机械动力新生代
create interiors|机械动力内饰|interiors
create copycats|机械动力更多伪装板|copycats
create bells whistles|机械动力鸣笛|bellsandwhistles
create deco|机械动力装饰
create connected|机械动力连接
flywheel|飞轮
ponder|思索
applied energistics 2|应用能源2/应用能源/应用动力|ae2,applied-energistics-2
refined storage|精致存储/精炼存储
mekanism|通用机械/通用机器
mekanism generators|通用机械发电机
immersive engineering|沉浸工程/沉浸式工程
industrial foregoing|工业先锋
industrial craft|工业时代/工业2|ic2
thermal foundation|热力基本
thermal expansion|热力膨胀
powah|能量设备
productive bees|资源蜜蜂/生产蜜蜂
botania|植物魔法/自然魔法
ars nouveau|新生魔艺/魔艺
blood magic|血魔法
iron's spells|铁魔法/铁氏魔法/铁之魔法书|irons_spellbooks,irons-spells-n-spellbooks
twilight forest|暮色森林/暮色|the-twilight-forest
aether|天境/以太|the-aether
blue skies|蔚蓝浩空/蓝天
the bumblezone|蜜蜂领域|bumblezone
deeper and darker|更深更暗
alex's mobs|Alex的生物/动物世界|alexsmobs
alex's caves|Alex的洞穴|alexscaves
citadel|城堡前置
ice and fire|冰火传说/冰与火之歌|iceandfire
biomes o plenty|超多生物群系/丰富的生物群系
terralith|地形重塑/大地之灵
tectonic|地壳构造
regions unexplored|未探之境
betterend|更好的末地
betternether|更好的下界
yung's api|结构优化前置|yungsapi
yung's better mineshafts|更好的废弃矿井|bettermineshafts
yung's better dungeons|更好的地牢|betterdungeons
towns and towers|城镇与高塔
when dungeons arise|当地牢浮现时|dungeons_arise
minecolonies|模拟殖民地/殖民地
sophisticated wolves|聪明的狼
quark|夸克
supplementaries|锦致装饰/补充内容
handcrafted|手工艺
chipped|雕凿工艺
framedblocks|框架方块
rechiseled|重雕石刻
another furniture|更多家具
building gadgets|建筑小帮手
effortless building|轻松建造
chisel|凿子
domum ornamentum|建筑装饰
fallingtree|连锁砍树/一键砍树
ftb ultimine|连锁挖矿/一键挖矿
ore excavation|矿石挖掘
tinkers construct|匠魂|tconstruct
swingthroughgrass|穿草攻击
epic fight|史诗战斗
better combat|更好的战斗/战斗优化
playeranimator|玩家动画
touhou little maid|车万女仆/东方小女仆/女仆
yes steve model|是史蒂夫模型/自定义玩家模型|ysm
timeless and classics zero|永恒枪械工坊零/永恒枪械工坊|tacz,timeless-and-classics-zero
simple voice chat|简易语音聊天/语音聊天|voicechat
plasmovoice|等离子语音
sound physics remastered|声音物理重制版
ambient sounds|环境音效/环境音|ambientsounds6
presence footsteps|身临其境的脚步声
lambdynamiclights|动态光源
continuity|连接纹理/连续性
entity texture features|实体纹理特性|entity_texture_features
entity model features|实体模型特性|entity_model_features
physics mod|物理模组
not enough animations|更多动画/动作丰富
first person model|第一人称模型|firstperson
replaymod|录像回放/回放/录像|replay-mod
zoomify|缩放/望远镜
better f3|更好的调试界面
chat heads|聊天头像
fancymenu|自定义主菜单/花式菜单
better advancements|更好的进度
advancement plaques|进度牌匾
skin layers 3d|三维皮肤层|3dskinlayers
essential|联机助手
e4mc|局域网联机
i18nupdatemod|自动汉化更新/汉化更新
spark|性能分析/火花
all the mods 10|万用整合包10/全模组10
better mc|更好的我的世界|better-mc-forge-bmc4,better-mc-fabric-bmc2
cobblemon|方可梦/宝可梦|cobblemon-fabric
pixelmon|像素精灵/神奇宝贝
rlcraft|真实生存
prominence ii|卓越2|prominence-2-fabric,prominence-2-hasturian-era
create aeronautics|机械动力航空学/航空学|aeronautics
create diesel generators|机械动力柴油动力/柴油发电机|createdieselgenerators
create central kitchen|机械动力中央厨房/中央厨房|central_kitchen
create design n decor|机械动力设计与装饰|design_decor
create jetpack|机械动力喷气背包
create dragons plus|机械动力龙之扩展
create better fps|机械动力帧率优化
sophisticated storage create integration|精妙存储与机械动力联动
kubejs create|机械动力脚本联动
ars creo|新生魔艺与机械动力联动
azurelib|蔚蓝动画库
hypertubes|高速管道
simple backups|简易备份
tempad|时间平板
veinminer|矿脉挖掘
ocean's delight|海洋乐事/海之乐事
alex's delight|Alex的乐事/亚历克斯的乐事
ender's delight|末影乐事
my nether's delight|我的下界乐事
nether's delight|下界乐事
chef's delight|厨师乐事|chefs-delight-forge
end's delight|末地乐事
brewin and chewin|酿酒与咀嚼/酿酒与美食
display delight|展示乐事
twilight's flavors delight|暮色风味乐事/暮色乐事
storage delight|储物乐事|storage-delight-forge
miner's delight|矿工乐事|miners-delight-plus
crabber's delight|捕蟹乐事
autochef's delight|自动烹饪乐事
farmer's knives|农夫刀具
cultural delights|文化乐事
rustic delight|乡野乐事
more delight|更多乐事
veggies delight|蔬菜乐事
fungi delight|菌菇乐事
farmer's delight extended|农夫乐事扩展
farmers croptopia|农夫乐事与作物盛景联动
cobbleverse|方可梦宇宙|cobbleverse-cobblemon
the pixelmon modpack|像素精灵整合包
skyfactory 4|天空工厂4/天空工厂四
skyfactory 5|天空工厂5/天空工厂五
all the mods 10 sky|万用整合包10空岛版/全模组10空岛
all the mods 11|万用整合包11/全模组11
deceasedcraft|亡者世界/已逝之城
zombie invade 100 days|僵尸入侵百日生存
vanilla perfected|完善原版
sodiumplus|钠增强整合包
skyblock enhanced|空岛增强
cave horror project|恐怖洞穴计划|cave-horror-project-modpack
fresh smooth|清新流畅
simply optimized|简单优化
hard rock terrafirmacraft|硬核群峦传说
terrafirmacraft|群峦传说/群峦
enigmatica 6|谜一样的世界6
stoneblock 3|石头世界3|ftb-stoneblock-3
oneblock|单方块空岛/单方块
skyblock|空岛生存/空岛
fabulously optimized|极致优化/终极优化"""


# Keep CurseForge category identifiers intact. Only localize the labels.
CF_CATEGORIES = {
    "Map and Information": "地图与信息",
    "Armor, Tools, and Weapons": "盔甲、工具与武器",
    "Adventure and RPG": "冒险与角色扮演",
    "Utility & QoL": "实用与便利",
    "Food": "食物",
    "API and Library": "接口与前置库",
    "Education": "教育",
    "Miscellaneous": "杂项",
    "Server Utility": "服务器工具",
    "Technology": "科技",
    "World Gen": "世界生成",
    "Integrated Dynamics": "集成动力",
    "Storage": "仓储",
    "Structures": "结构",
    "Addons": "附属模组",
    "Bug Fixes": "问题修复",
    "Farming": "农业",
    "Magic": "魔法",
    "Galacticraft": "星系",
    "Automation": "自动化",
    "Redstone": "红石",
    "Processing": "加工",
    "Twitch Integration": "Twitch 联动",
    "Mobs": "生物",
    "Skyblock": "空岛",
    "Cosmetic": "装饰",
    "Performance": "性能优化",
    "Player Transport": "交通",
    "Buildcraft": "建筑管道",
    "Ores and Resources": "矿石与资源",
    "Thaumcraft": "神秘时代",
    "Dimensions": "维度",
    "Biomes": "生物群系",
    "Energy": "能源",
    "Energy, Fluid, and Item Transport": "能源、流体与物品运输",
    "Genetics": "遗传学",
    "Forestry": "林业",
    "CreativeMode": "创造模式",
    "Horror": "恐怖",
    "Small / Light": "轻量",
    "Sci-Fi": "科幻",
    "FTB Official Pack": "FTB 官方整合包",
    "Vanilla+": "原版增强",
    "Multiplayer": "多人",
    "Mini Game": "小游戏",
    "Combat / PvP": "战斗与竞技",
    "Quests": "任务",
    "Tech": "科技",
    "Exploration": "探索",
    "Map Based": "地图玩法",
    "Extra Large": "超大型",
    "Hardcore": "极限生存",
    "Expert": "高难度",
}


NAMES = {}
KEYWORDS = {}
ALIASES = {}
for line in TERMS.splitlines():
    raw, names, extra = (line + "|").split("|")[:3]
    name = names.split("/")[0]
    ALIASES[name] = names.replace("/", " ")
    for key in [raw, *extra.split(",")]:
        if key:
            NAMES.setdefault(norm(key), name)
    for alias in names.split("/"):
        KEYWORDS.setdefault(norm(alias), raw)


def fallback(*labels):
    return next((NAMES[norm(v)] for v in labels if v and norm(v) in NAMES), "")


def lookup(*labels):
    result = catalog.current.get().find(labels)
    return result.zh if result else fallback(*labels)


def category(label):
    return CF_CATEGORIES.get(label) or fallback(label) or label


def offline_query(text, *, partial=True):
    if not HAN.search(text):
        return text
    q = norm(text)
    if q in KEYWORDS:
        return KEYWORDS[q]
    if partial and len(q) >= 2:
        # Match partial Chinese titles and mixed aliases such as 机械动力 steam.
        choices = [v for k, v in KEYWORDS.items() if q in k]
        if choices:
            return choices[0]
        for alias in sorted(KEYWORDS, key=len, reverse=True):
            if q.startswith(alias) and q[len(alias) :].isascii():
                return KEYWORDS[alias] + " " + q[len(alias) :]
    return text


def resolve(text, kind, source):
    if not HAN.search(text):
        return text, None
    index = catalog.current.get()
    record = index.search(text, kind, source)
    alias = offline_query(text, partial=False)
    if not record and alias == text:
        record = index.search(text, kind, source, partial=True)
    if record:
        # Some project titles contain emojis or suffixes that APIs handle inconsistently.
        words = re.sub(r"[^\w .:+&'’!-]", " ", record.keyword(source))
        value = " ".join(words.split())[:120] or record.platform(source)
        if value.isdecimal() or not value:
            value = record.platform(source)
        return (value, record) if value else (text, None)
    return offline_query(text), None


def query(text, kind="mod", source="modrinth"):
    return resolve(text, kind, source)[0]


def local_names(item):
    prefix = re.match(r"^\[([^\[\]]{1,48})\]", item["file"])
    note = prefix[1] if prefix and HAN.search(prefix[1]) else ""
    origin = item.get("source", {})
    index = catalog.current.get()
    record = index.match("mod", origin.get("provider"), origin.get("slug"))
    if not record:
        record = index.find((item["name"], *item["ids"]), ids=item["ids"])
    base = fallback(*item["ids"], item["name"], origin.get("project"))
    display = note or item.get("localized") or (record.zh if record else base)
    aliases = [ALIASES.get(base, "")]
    if record:
        aliases.extend([record.zh, record.short, record.en, record.cf, record.mr])
    return display, " ".join(aliases).strip()


def local(item):
    return local_names(item)[0]


def filename(row):
    name = row["file"]["filename"]
    if (
        network.pref("fileNames") != "chinese"
        or row.get("present")
        or name.startswith("[")
    ):
        return name
    prefix = lookup(
        row.get("project"),
        row.get("slug"),
        row["title"].split(" · ")[0],
        re.split(
            r"[-_+](?:forge|neoforge|fabric|quilt|v?\d|mc\d)",
            name,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0],
    )
    record = catalog.current.get().match(
        "mod", row.get("provider", "modrinth"), row.get("slug")
    )
    if record:
        prefix = record.zh
    # Chinese names may contain a slash between aliases, colons, or other reserved characters.
    prefix = re.sub(r'[\\/:*?"<>|\[\]\x00-\x1f]', "·", prefix).strip(" .·")[:80]
    if prefix:
        result = f"[{prefix}] {name}"
        if len(result) <= 210:
            return result
    return name


def translate(http, source, hits):
    if (
        network.pref("language") == "en"
        or not network.pref("translate")
        or network.pref("communitySource") == "official"
        or not hits
    ):
        return
    cf = source == "curseforge"
    try:
        body = (
            {"modids": [int(x["id"]) for x in hits]}
            if cf
            else {"project_ids": [x["id"] for x in hits]}
        )
        r = http.post(
            network.MCIM + "/translate/" + source,
            json=body,
            timeout=(2, 3),
            allow_redirects=False,
        )
        if r.status_code != 200:
            return
        values = {str(x["modid" if cf else "project_id"]): x for x in r.json()}
        for h in hits:
            tr = values.get(str(h["id"]))
            if (
                tr
                and tr.get("original", "").strip() == h["desc"].strip()
                and isinstance(tr.get("translated"), str)
                and tr["translated"].strip()
            ):
                h["original"] = h["desc"]
                h["desc"] = tr["translated"].strip()[:1200]
    except (ValueError, TypeError, KeyError, requests.RequestException, AttributeError):
        return


def discover(search, params, source, http):
    q = params.get("query", "").strip()
    kind = params.get("kind", "mod")
    keyword, record = resolve(q, kind, source)
    index = catalog.current.get()
    target = record.platform(source) if record else ""
    data = search(**dict(params, query=keyword))
    if (
        target
        and not params.get("offset")
        and params.get("order", "relevance") == "relevance"
        and not any(h["slug"].lower() == target for h in data["hits"])
    ):
        # A localized title can match a different fork. Ask the same filtered
        # endpoint for the platform-specific identifier before accepting that order.
        alt = target
        if source == "curseforge":
            path = "mc-mods" if kind == "mod" else "modpacks"
            alt = f"https://www.curseforge.com/minecraft/{path}/{target}"
        if alt != keyword:
            try:
                other = search(**dict(params, query=alt))
                exact = next(
                    (h for h in other["hits"] if h["slug"].lower() == target), None
                )
                if exact:
                    data["hits"].insert(0, exact)
                    data["total"] = max(len(data["hits"]), data["total"])
            except (ValueError, requests.RequestException):
                pass
    if keyword != q and not data["hits"] and not params.get("offset"):
        data = search(**params)
    for hit in data["hits"]:
        row = index.match(kind, source, hit["slug"]) or index.find((hit["name"],), kind)
        hit["zh"] = row.zh if row else fallback(hit["slug"], hit["name"], hit["id"])
        if norm(hit["zh"]) == norm(hit["name"]):
            hit["zh"] = ""
        if (
            source == "curseforge"
            and "categories" in hit
            and network.pref("language") != "en"
        ):
            hit["categories"] = list(
                dict.fromkeys(category(c) for c in hit["categories"])
            )
    if keyword != q:
        data["keyword"] = keyword
        if params.get("order", "relevance") == "relevance":
            data["hits"].sort(
                key=lambda h: (
                    h["slug"].lower() != target,
                    norm(h["zh"]) != norm(q),
                    norm(h["slug"]) != norm(keyword),
                )
            )
    translate(http, source, data["hits"])
    return data
