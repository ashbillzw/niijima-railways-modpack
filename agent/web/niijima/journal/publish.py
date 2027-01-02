"""Render manually edited articles from journal/issues into the static website."""
from datetime import date
from html import escape
from pathlib import Path
import re
from urllib.parse import quote

from markdown_it import MarkdownIt
from markdown_it.token import Token

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT.parent / "dist" / "journal"
LINK_COVER_TITLES = False  # Switch all feature headlines between plain text and single-issue links.


def render_story(markdown, text):
    """Use Markdown image titles as layout hints, keeping the actual alt text."""
    env = {}
    tokens = markdown.parse(text, env)
    side = "right"
    positions = {"左": "left", "右": "right", "居中": "center"}
    for start, body, end in zip(tokens, tokens[1:], tokens[2:]):
        if start.type != "paragraph_open" or start.level or body.type != "inline":
            continue
        parts = [t for t in body.children if t.type not in ("softbreak", "hardbreak")
                 and not (t.type == "text" and not t.content.strip())]
        if len(parts) == 2 and all(t.type == "image" for t in parts):
            start.attrSet("class", "picture-pair")
            body.children = parts
            continue
        # 单独居中的日期图直接显示日期，正文无需脚本或切换控件。
        if (len(parts) == 1 and parts[0].type == "image"
                and parts[0].attrGet("title") == "居中"
                and re.fullmatch(r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}", parts[0].content)):
            image = parts[0]
            image.attrs.pop("title")
            start.tag = end.tag = "figure"
            start.attrSet("class", "picture-center network")
            body.children = [Token("figcaption_open", "figcaption", 1),
                             Token("text", "", 0, content=image.content),
                             Token("figcaption_close", "figcaption", -1), image]
            continue
        for i, token in enumerate(body.children):
            if token.type != "image":
                continue
            place = positions.get(token.attrGet("title"))
            if place:
                token.attrs.pop("title")
            if len(parts) == 1:
                place = place or side
                start.attrSet("class", "picture-" + place)
            elif not place:
                continue
            elif place != "center" and (i == 0 or body.children[i - 1].type in ("softbreak", "hardbreak")):
                token.attrSet("class", "picture-" + place)
            else:
                raise ValueError("环绕图放在行首，居中大图单独成段")
            if place != "center":
                side = "left" if place == "right" else "right"
    return markdown.renderer.render(tokens, markdown.options, env)


def commemorative_story(markdown, text):
    """第三期的车头图注和两组涂装对比。图签取自各图片的 Markdown 标题。"""
    opening, specs, front, caption, side, detail, origin, closing = text.strip().split("\n\n")

    def comparison(block, attr=""):
        figures = []
        for line in block.splitlines():
            image, = markdown.parseInline(line)[0].children
            if image.type != "image" or not image.attrGet("title"):
                raise ValueError("第三期对照图需要图签")
            label = escape(image.attrs.pop("title"))
            photo = markdown.renderer.renderInline([image], markdown.options, {})
            figures.append(f"<figure>{photo}<figcaption>{label}</figcaption></figure>")
        if len(figures) != 2:
            raise ValueError("第三期对照图应成对出现")
        return f'<div class="picture-pair"{attr}>{"".join(figures)}</div>\n'

    photo = render_story(markdown, front).strip().removeprefix('<p class="picture-right">').removesuffix("</p>")
    note = re.sub(r"00[12]（[左右]）", r"<span>\g<0></span>", markdown.renderInline(caption))
    lead = markdown.render(opening + "\n\n" + specs).replace("深板岩镶边。", "<span>深板岩镶边。</span>")
    return (f'<div class="lead"><figure class="picture-right">{photo}<figcaption>{note}</figcaption></figure>'
            f'{lead}</div>\n' + comparison(side) + markdown.render(detail)
            + comparison(origin, " data-origin") + markdown.render(closing))


def feature(body, title, title_link, author, markdown, anchor, day):
    metadata, text = body.split("\n\n", 1)
    fields = dict(line.split("：", 1) for line in metadata.splitlines())
    number = fields["期号"]
    if not number.isdecimal() or not text.strip():
        raise ValueError("需要期号和正文")
    cover, avatar = fields["封面"], fields["头像"]
    for image in (cover, avatar):
        if not image.startswith("/v3/") or ".." in image.split("/"):
            raise ValueError(f"需要同站配图：{image}")
    wrap = fields.get("插图", "环绕") == "环绕"
    layout = "story wrap" if wrap else "story"
    if fields.get("开篇") == "高亮":
        layout += " highlight-opening"
    if fields.get("结尾") == "落款":
        layout += " signed-ending"
    if anchor == "issue-2026-12-30-nrm2a":
        story = commemorative_story(markdown, text)
    else:
        story = render_story(markdown, text) if wrap else markdown.render(text)
    shortcut = f'<a href="#{anchor}"><img src="{escape(cover)}" alt=""><b>{number}</b><span>{title}</span></a>'
    article = f"""<article class="edition" id="{anchor}">
      <div class="mini-cover" aria-hidden="true">
        <img src="{escape(cover)}" alt="">
        <span>第 <b>{number}</b> 期</span>
        <strong>{title}</strong>
        <div class="author"><picture><img src="{escape(avatar)}" alt=""></picture>{escape(author)}</div>
      </div>
      <header class="cover">
        <img class="cover-photo" src="{escape(cover)}" alt="" fetchpriority="high">
        <div class="edition-bar">
          <a class="edition-name" href="/v3/journal/#{anchor}" target="_parent">
            <svg aria-hidden="true" viewBox="0 0 64 64" fill="currentColor"><path d="M4 57V7H16L37 35V24H51V57H39L18 29V57Z M22 7H61V19H31Z"/></svg>新岛通讯
          </a>
          <a class="contribute" href="/v3/feedback/?tab=journal" target="_parent">
            <svg aria-hidden="true" viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
              <path d="m3 20 1-5L16.8 2.2a1.6 1.6 0 0 1 2.3 0l2.1 2.1a1.6 1.6 0 0 1 0 2.3L8 19zM14.5 4.5l4.4 4.4"/>
            </svg>投稿
          </a>
        </div>
        <div class="edition-heading">
          <div class="issue">第 <b>{number}</b> 期</div>
          <h1>{title_link if LINK_COVER_TITLES else title}</h1>
          <p>{escape(fields["副标题"])}</p>
          <div class="author">
            <picture><img src="{escape(avatar)}" alt=""></picture>
            <span>{escape(author)}<time datetime="{day}">{day.replace("-", ".")}</time></span>
          </div>
        </div>
      </header>
      <div class="{layout}">{story}</div>
    </article>"""
    return article, shortcut


def publish(source=ROOT / "issues", output=OUTPUT):
    template = (ROOT / "page.html").read_text(encoding="utf-8")
    markdown = MarkdownIt("commonmark", {"html": False})

    # In the home console, open submission and download pages outside the article iframe.
    def site_link(renderer, tokens, idx, options, env):
        if tokens[idx].attrGet("href").startswith("/v3/"):
            tokens[idx].attrSet("target", "_parent")
        return renderer.renderToken(tokens, idx, options, env)

    markdown.add_render_rule("link_open", site_link)
    issues = []
    titles = {}
    for path in sorted(source.glob("*.md"), reverse=True):
        day = date.fromisoformat(path.stem[:10]).isoformat()
        heading, author, body = path.read_text(encoding="utf-8").split("\n", 2)
        if not heading.startswith("# ") or not author.startswith("署名：") or not body.strip():
            raise ValueError(f"{path}: 需要标题、署名和正文")
        title = escape(heading[2:].strip())
        titles[path.stem] = title
        url = "/v3/journal/" + quote(path.stem) + "/"
        link = f'<a href="{url}" target="_parent">{title}</a>'
        if body.startswith("期号："):
            article, shortcut = feature(body, title, link, author[3:].strip(), markdown, "issue-" + escape(path.stem), day)
        else:
            shortcut = ""
            article = (f'<article><h2>{link}</h2><div class="byline"><time>{day}</time>'
                       f' · {escape(author[3:].strip())}</div>{markdown.render(body)}</article>')
        issues.append((path.stem, article, shortcut, f'<li><time>{day}</time>{link}</li>'))

    def write(directory, content, has_cover):
        directory.mkdir(parents=True, exist_ok=True)
        before, masthead, after = template.split("<!-- default masthead -->")
        page = before + ("" if has_cover else masthead) + after
        if has_cover:
            content += '\n    <script defer src="/v3/assets/journal.js"></script>'
        if directory != output:
            page = page.replace("<title>新岛通讯</title>", f"<title>{titles[directory.name]} · 新岛通讯</title>")
        page = page.replace("<!-- published issues -->", content)
        (directory / "index.html").write_text(page, encoding="utf-8", newline="\n")

    for slug, article, shortcut, _ in issues:
        write(output / slug, article, bool(shortcut))

    if not issues:
        write(output, "", False)
        return
    # Let old-style articles keep their original masthead and archive links.
    covers = [article for _, article, shortcut, _ in issues if shortcut]
    if not issues[0][2]:
        covers = []
    if len(covers) > 1:
        links = "".join(shortcut for _, _, shortcut, _ in issues)
        rail = f'<nav class="issue-rail" aria-label="新岛通讯"><div>{links}</div></nav>'
    else:
        rail = ""
    entries = "".join(entry for _, _, shortcut, entry in issues[1:] if not (covers and shortcut))
    archive = f"<ol>{entries}</ol>" if entries else ""
    write(output, rail + "".join(covers or [issues[0][1]]) + archive, bool(covers))


if __name__ == "__main__":
    publish()
