"""从全稿生成 Patchouli 85 资源。只处理本书使用的 Markdown 子集。"""
import argparse
import html
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = HERE.parent / "服务器教程书全稿-20261218.md"
OUTPUT = ROOT / "pack/overrides/kubejs/assets/yukisaki/patchouli_books/server_guide/en_us"

# 条目 ID 也用于首次入服和书签，调序时跟随标题移动。
CHAPTERS = {
    "入服与求助": ("welcome", "book", {
        "加入服务器": "joining oak_door", "提供担保": "sponsor name_tag",
        "新手礼包与教程书": "starter chest", "如何求助": "help writable_book"}),
    "新岛币、交易与邮件": ("economy", "numismatics:crown", {
        "硬币与余额": "coins numismatics:spur", "如何获取新岛币": "earning diamond",
        "银行、店铺和授权": "banking numismatics:bank_terminal", "收发邮件与支付邮费": "mail paper",
        "在商店购买新岛礼盒": "shop yukisaki:gift_box_normal"}),
    "玩家模型与配方": ("player", "player_head", {
        "选择模型与播放动作": "model armor_stand", "用拼音和英文搜配方": "recipes crafting_table"}),
    "地图、领地与物品安全": ("land", "map", {
        "看地图、划领地与调整范围": "claims compass", "组队、授权与访客权限": "teams shield",
        "找回墓碑": "grave gravestone:gravestone"}),
    "查线路与乘车换乘": ("travel", "minecart", {
        "查线路与找站台": "routes oak_sign", "乘车与换乘": "riding create:red_seat"}),
    "铺轨、组车与运行": ("railway", "create:track", {
        "铺轨和设置车站": "track create:track_station", "组装列车与布置车厢": "assembly create:controls",
        "写一张往返时刻表": "schedule create:schedule", "让两列车安全交会": "signals create:track_signal"}),
    "电力、燃料与列车广播": ("systems", "pantographsandwires:pantograph", {
        "架设接触网与排查断电": "catenary pantographsandwires:catenary_wire_coil", "准备音乐与设置报站": "announcements netmusic:computer",
        "让车门跟随时刻表": "doors create:train_door", "给列车和飞机选燃料": "fuel lava_bucket"}),
    "美团外卖": ("delivery", "bread", {
        "骑手接单、备餐与送达": "courier golden_carrot", "顾客点餐和撤单": "ordering bowl",
        "报酬与特殊订单": "rewards numismatics:cog"}),
    "作物、料理与饮品": ("cooking", "farmersdelight:cooking_pot", {
        "种子、面包、米饭": "crops wheat_seeds", "巧克力条与热可可": "cocoa farmersdelight:hot_cocoa",
        "糖浆、奶茶与果汁装瓶": "drinks kaleidoscope_tavern:watermelon_juice"}),
    "炼药锅实验室": ("cauldrons", "cauldron", {
        "查看余量与加热": "heating campfire", "混药、稀释和药箭": "potions brewing_stand",
        "果酱、果冻与乳制品": "jam fruitsdelight:apple_jello", "自动进出料与收取奶酪": "automation create:mechanical_pump",
        "染色与清洗": "dye red_dye"}),
    "建筑、装饰与小玩法": ("building", "bricks", {
        "兑换蓝图与制作装饰": "blueprints yuushya:traffic_blueprint", "线路材料与建材替代": "materials pantographsandwires:copper_wire",
        "你知道吗？": "trivia lead"}),
}
KEYS = {"Alt＋Y": "key.yes_steve_model.player_model.desc",
        "Z": "key.yes_steve_model.animation_roulette.desc"}
SHOP_KEYS = {"新岛礼盒": "normal", "新岛礼盒【SR以上确定】": "sr", "新岛礼盒【SSR以上确定】": "ssr"}


def lines(text):
    # 书页正文宽 116 px。为字重、按键修饰符和换行保留余量。
    text = re.sub(r"\$\(k:[^)]+\)", "按键组合", text)
    total = 0
    text = text.replace("$(br2)", "\n\n").replace("$(br)", "\n")
    for line in re.sub(r"\$\([^)]*\)", "", text).split("\n"):
        width = sum(6 if c.isascii() else 10 for c in line)
        total += max(1, (width + 107) // 108)
    return total


# 指定条目按全稿段落分页，从第 0 段计。表格算一段。
PAGE_STARTS = {"joining": (1,), "mail": (1,), "shop": (2,), "doors": (2, 4, 5, 6),
               "blueprints": (2,), "automation": (1,)}
LINE_STARTS = {
    "joining": ("QQ ", "需要一位老玩家", "并输入 ", "调整生存模式", "提供一些",
                "方便熟悉", "也避免出现", "「熊孩子」", "只要尊重", "不要故意破坏"),
    "mail": ("点击邮箱按钮", "领取附件", "所有在线玩家"),
    "shop": ("获得随机稀有度", "待奖池制作完成后", "可以抽取奖品"),
    "doors": ("按行驶方向算", "停车时按进站方向算", "（折返站也一样）",
              "且时刻表要求开门", "时刻表要求开门，", "满足其一即可"),
    "courier": ("加编号可接单", "报酬和送达坐标", "到主世界的指定坐标交单"),
    "automation": ("水、牛奶和药水", "按液量输出", "空锅为 0", "检测信号从", "空锅也输出"),
    "blueprints": ("窗、额外形状", "餐饮、招牌、生物"),
}


def pages(entry, body, inline):
    # 在解析链接和指令之前断行，保留原稿中的完整标记。
    for phrase in LINE_STARTS.get(entry, ()):
        body = body.replace(phrase, "$(br)" + phrase)
    if entry == "joining":
        for phrase in ("初次游玩时", "或请联系管理员", "最重要的是"):
            body = body.replace(phrase, "$(br2)" + phrase)
    elif entry == "mail":
        body = re.sub(r"。(?=\S)", "。$(br2)", body).replace(" $(br)", "$(br)")
    blocks = []
    for raw in body.strip().split("\n\n"):
        if raw.startswith("|"):
            header, _, *data = raw.splitlines()
            def cells(line):
                return [inline(c.strip()) for c in line.strip("|").split("|")]
            labels = cells(header)
            if entry == "mail" and labels[0] == "收件人":
                # 书页只有 116 px，每种收件范围分开列出，避免邮费与上限串行。
                rows = []
                for row in map(cells, data):
                    row[0] = row[0].replace("（", "$(br)　　　（", 1)
                    rows.append("$(br)".join(f"$(bold){label}$() {value}"
                                             for label, value in zip(labels, row, strict=True)))
                blocks.append("$(br2)".join(rows))
            elif entry == "automation":
                # 中文状态名和全角空格均为 9 px，表头只换色，避免粗体改变列宽。
                rows = [labels, *map(cells, data)]
                width = max(len(state) for state, _ in rows) + 1
                signal_rows = [state.ljust(width, "　") + signal for state, signal in rows]
                signal_rows[0] = f"$(#854122){signal_rows[0]}$()"
                blocks.append("$(br)".join(signal_rows))
            elif entry == "fuel":
                # 燃料名长短不同，倍率紧跟对应的效率标签，保留原稿的加粗。
                rows = [f"$(bold)$(#854122){labels[0]}$()"]
                for name, *values in map(cells, data):
                    rows.append(f"$(bold){name}$()")
                    rows.extend(f"{label} {value}" for label, value in zip(labels[1:], values, strict=True))
                blocks.append("$(br)".join(rows))
            elif entry in {"starter", "shop", "announcements", "doors", "courier", "jam", "blueprints"}:
                heading = "其他模组教程书：" if entry == "starter" else "  ".join(labels)
                title = f"$(bold)$(#854122){heading}$()"
                rows = []
                for name, *details in map(cells, data):
                    if entry == "starter":
                        name = f"「{name}」"
                    elif entry == "shop":
                        details[0] += f"  $(c:/商店 {SHOP_KEYS[name]})[购买]$(/c)"
                    if entry != "courier":  # 指令已有颜色标记
                        name = f"$(bold){name}$()"
                    rows.append("$(br)".join([name, *details]))
                gap = "$(br)" if labels[0] in {"车门模式", "硬币"} else "$(br2)"
                # 美团目录左页只容纳 12 行。保留组间空行，表头后直接接第一条指令。
                after_title = "$(br)" if entry == "courier" else gap
                blocks.append(title + after_title + gap.join(rows))
            else:
                title = "$(bold)" + "　".join(labels) + "$()"
                blocks.append("$(br)".join([title] + ["　".join(cells(d)) for d in data]))
        elif raw.startswith("**") and raw.count("**") == 2 and raw.endswith("**"):
            blocks.append(inline(raw) + "$(br)")
        else:
            blocks.append(inline(raw))
    starts = PAGE_STARTS.get(entry)
    result = []
    for i, block in enumerate(blocks):
        if not result or (starts and i in starts):
            result.append(block)
        elif result[-1].endswith("$(br)"):
            result[-1] += block
        elif starts or lines(result[-1]) + 1 + lines(block) <= (11 if len(result) == 1 else 13):
            result[-1] += "$(br2)" + block
        else:
            result.append(block)
    return [{"type": "patchouli:text", "text": text} for text in result]


def item_id(item):
    return item if ":" in item else "minecraft:" + item


def generate():
    source = SOURCE.read_text(encoding="utf-8-sig")
    urls = dict(re.findall(r"^\[(\w+)\]: (https://\S+)$", source, re.M))
    footer = (ROOT / "agent/web/niijima/dist/_includes/footer.html").read_text(encoding="utf-8")
    qq = html.unescape(re.search(r'https://qm\.qq\.com/[^"]*group_code=549428882[^"]*', footer)[0])
    anchors = {}
    for title, (category, _, entries) in CHAPTERS.items():
        anchors[title.replace("、", "")] = category
        for name, spec in entries.items():
            anchors[name.replace("、", "")] = spec.split()[0]

    def inline(text):
        text = re.sub(r"\[([^\]]+)\]\[(\w+)\]", lambda m: f"$(l:{urls[m[2]]}){m[1]}$(/l)", text)
        text = re.sub(r"\[([^\]]+)\]\(#([^)]+)\)", lambda m: f"$(l:{anchors[m[2]]}){m[1]}$(/l)", text)
        for label, key in KEYS.items():
            text = text.replace(f"**{label}**", f"$(k:{key})")
        text = text.replace("549428882", f"$(l:{qq})549428882$(/l)")
        text = re.sub(r"\*\*(.+?)\*\*", r"$(bold)\1$()", text)
        return re.sub(r"`([^`]+)`", r"$(#854122)\1$()", text)

    files = {}
    chapters = re.split(r"^## ", source.split("\n[network]:")[0], flags=re.M)[1:]
    for i, chapter in enumerate(chapters):
        title, body = chapter.split("\n", 1)
        intro, *sections = re.split(r"^### ", body, flags=re.M)
        category, icon, entries = CHAPTERS[title]
        # 第六章有独立导语。其他章在目录左侧摘录首段，条目仍可独立阅读。
        preview = intro.strip() or sections[0].split("\n\n")[1]
        for j, section in enumerate(sections):
            name, body = section.split("\n", 1)
            entry, item = entries[name].split()
            content = pages(entry, body, inline)
            if j == 0:
                # 首段是表格时，目录直接复用已经排好的首页，避免露出 Markdown 分隔符。
                if preview.startswith("|"):
                    description = content[0]["text"]
                else:
                    description = "$(br2)".join(map(inline, preview.split("\n\n")))
                files[f"categories/{category}.json"] = dict(name=title, icon=item_id(icon),
                    sortnum=i, description=description)
            files[f"entries/{entry}.json"] = dict(name=name, category="yukisaki:" + category,
                icon=item_id(item), sortnum=j, read_by_default=True, pages=content)
        if len(sections) != len(entries):
            raise ValueError(f"章节数量不匹配 {title}")
    if len(files) != len(anchors) or len(chapters) != len(CHAPTERS):
        raise ValueError("目录与条目 ID 不匹配")
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    files = generate()
    extra = {p.relative_to(OUTPUT).as_posix() for p in OUTPUT.rglob("*.json")} - files.keys()
    if extra:
        raise SystemExit(f"存在未引用文件 {sorted(extra)}")
    for name, data in files.items():
        path = OUTPUT / name
        content = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if check:
            if path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"请更新 {name}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
    print(len(CHAPTERS), "chapters,", len(files)-len(CHAPTERS), "entries,",
          sum(len(f.get("pages", [])) for f in files.values()), "pages")
