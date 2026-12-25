#!/usr/bin/env python3
"""Генерує окрему сторінку для кожної новини й розслідування (для пошуку Google) + sitemap.xml і robots.txt.
Запускається ботом перед кожною публікацією сайту: python3 gen_pages.py"""
import re
import json
import html
import hashlib
from datetime import datetime
from pathlib import Path

import porady
import build   # перебудовує статичні сторінки й дає render(), page_hero(), SITE_URL

ROOT = Path(__file__).parent
DATA = ROOT / "data"
NEWS_DIR, INV_DIR = "novyny", "rozsliduvannia"
SAFE = re.compile(r"&lt;(/?)(b|i)&gt;")


def load(name):
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except Exception:
        return []


def title_of(h):
    m = re.search(r"<b>(.*?)</b>", h or "", re.S)
    t = re.sub(r"<[^>]+>", "", m.group(1) if m else (h or "")).strip()
    return (t or "Новина гільдії")[:140]


def safe_html(h):
    t = SAFE.sub(r"<\1\2>", html.escape(h or ""))
    t = re.sub(r"&lt;a href=&quot;(https?://[^&\"\s]+)&quot;&gt;(.*?)&lt;/a&gt;", r'<a href="\1" target="_blank" rel="noopener">\2</a>', t)
    return "<p>" + t.replace("\n\n", "</p><p>").replace("\n", "<br>") + "</p>"


def slug(item):
    return hashlib.sha1((item.get("date", "") + item.get("html", "") + item.get("title", "")).encode()).hexdigest()[:10]


def ld(kind, title, date, url, desc, modified=""):
    return ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": kind, "headline": title[:110], "datePublished": date,
        "dateModified": modified or date, "inLanguage": "uk", "description": desc[:200], "mainEntityOfPage": url,
        "publisher": {"@type": "NGO", "name": "ГО «Південна правозахисна гільдія»",
                      "logo": {"@type": "ImageObject", "url": build.SITE_URL + "assets/emblem.png"}},
        "author": {"@type": "Organization", "name": "ГО «Південна правозахисна гільдія»"}}, ensure_ascii=False) + "</script>")


def article(file, crumb, eyebrow, title, date, body, links, kind, modified=""):
    plain = re.sub(r"<[^>]+>", " ", body)
    desc = re.sub(r"\s+", " ", plain).strip()[:180].replace('"', "'")
    url = build.SITE_URL + file
    day = date[:10]
    page = (build.page_hero(crumb, eyebrow, html.escape(title), f"Опубліковано {day}")
            + f'<section><div class="wrap" style="max-width:820px"><article class="news-card" style="padding:clamp(22px,4vw,40px)">'
              f'<div class="news-body">{body}</div><div class="news-links">{links}</div></article>'
              f'<p style="margin-top:28px"><a class="btn btn-gold" href="https://t.me/yurist_na_antidepresantah_bot?start=zvernennya" '
              f'target="_blank" rel="noopener">📨 Подати звернення до гільдії</a></p></div></section>')
    build.render(file, title, desc, page, ld(kind, title, date, url, desc, modified), og_type="article")


def fmt_day(d):
    return ".".join(reversed((d or "")[:10].split("-")))


def plain(h, n=260):
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|\[F\d+\]", " ", h or "")).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def teaser(url, title, date, text, cls="news-card"):
    """Картка-посилання в самому HTML: її бачать пошуковики й нейромережі, які не виконують скрипти."""
    return (f'<article class="{cls}"><div class="news-meta"><time datetime="{html.escape(date)}">{fmt_day(date)}</time></div>'
            f'<h3><a href="{html.escape(url)}">{html.escape(title)}</a></h3><p>{html.escape(text)}</p></article>')


def inject(file, marker, content):
    p = ROOT / file
    s, n = re.subn(rf"(<div[^>]*\b{marker}\b[^>]*>).*?(</div>)", lambda m: m[1] + content + m[2], p.read_text(encoding="utf-8"), count=1, flags=re.S)
    assert n == 1, f"{file}: немає {marker}"
    p.write_text(s, encoding="utf-8")


HIDE = re.compile(r"\b(?:НААУ|РАУ|ВКДКА|КДКА|ВРКА)\b|[Рр]ад[аиіу] адвокатів")


def archive():
    """Усі сторінки новин, які колись опубліковано (у news.json лишаються тільки останні 60)."""
    out = {}
    for p in (ROOT / NEWS_DIR).glob("*.html"):
        s = p.read_text(encoding="utf-8")
        t, d = re.search(r"<h1>(.*?)</h1>", s, re.S), re.search(r'"datePublished": "([^"]*)"', s)
        if HIDE.search(html.unescape(re.sub(r"<[^>]+>", " ", s.split("<main>")[-1].split("</main>")[0]))):
            continue   # органи адвокатського самоврядування не виносимо в пошук
        if t and d and html.unescape(t[1]).strip() != "Мартин коментує":
            key = (html.unescape(t[1]).strip(), d[1][:10])
            out[key] = f"{NEWS_DIR}/{p.name}"
    return sorted(((d, t, u) for (t, d), u in out.items()), reverse=True)


def rss(items):
    from email.utils import format_datetime
    rows = []
    for x in items:
        try:
            when = format_datetime(datetime.fromisoformat(x["date"]))
        except Exception:
            continue
        u = build.SITE_URL + x["url"]
        rows.append(f"<item><title>{html.escape(x['title'])}</title><link>{u}</link><guid>{u}</guid><pubDate>{when}</pubDate>"
                    f"<description>{html.escape(x['text'])}</description></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f"<title>Південна правозахисна гільдія</title><link>{build.SITE_URL}</link><language>uk</language>"
            f'<atom:link href="{build.SITE_URL}feed.xml" rel="self" type="application/rss+xml"/>'
            "<description>Розслідування, відповіді влади й правові новини Одеси та Півдня України</description>\n" + "\n".join(rows) + "\n</channel></rss>\n")


def llms(inv):
    u = build.SITE_URL
    L = ["# Південна правозахисна гільдія", "",
         "> Громадська організація з Одеси, працює з 2015 року. Подає запити на публічну інформацію до органів влади Одеси та області, публікує їхні відповіді, "
         "веде розслідування за відкритими реєстрами й оскаржує відмови. Голова — юрист-правозахисник Юрій Григоренко. Мова сайту — українська.", "",
         "## Поради"] + [f"- [{t}]({u}{f}): {d}" for f, t, d, *_ in porady.PAGES] + ["", "## Громадський контроль",
         f"- [Результати]({u}rezultaty.html): кожен запит гільдії і що на нього відповіли",
         f"- [Документи від влади]({u}dokumenty.html): оригінали відповідей органів влади",
         f"- [Пан Мовчун]({u}movchun.html): органи, які не відповіли у строк",
         f"- [Розслідування та звіти]({u}zvity.html)", "", "## Розслідування"] + [f"- [{x['title']}]({u}{x['url']}): {fmt_day(x['date'])}" for x in inv] + [
         "", "## Про організацію", f"- [Про нас]({u}pro-nas.html)", f"- [Контакти]({u}kontakty.html)", f"- [Новини]({u}novyny.html) · [RSS]({u}feed.xml) · [Архів]({u}arkhiv.html)", ""]
    return "\n".join(L)


def main():
    urls = [(build.SITE_URL + ("" if f == "index.html" else f), None) for f, _ in build.NAV] + [(build.SITE_URL + p, None) for p in ("movchun.html", "rezultaty.html", "dokumenty.html", "privatnist.html", "porady.html", "arkhiv.html")]
    news = load("news.json")
    for n in news:
        n["url"] = f"{NEWS_DIR}/{slug(n)}.html"
        links = (f'<a href="{html.escape(n["source"])}" target="_blank" rel="noopener">Джерело</a>' if n.get("source") else "") + \
                (f' <a href="{html.escape(n["tg"])}" target="_blank" rel="noopener">Обговорити в Telegram →</a>' if n.get("tg") else "")
        article(n["url"], f'<a href="novyny.html">Новини</a>', "Новини гільдії", title_of(n.get("html")), n.get("date", ""),
                safe_html(re.sub(r"^\W{0,6}<b>.*?</b>\s*", "", n.get("html") or "", count=1, flags=re.S)), links, "NewsArticle")
    (DATA / "news.json").write_text(json.dumps(news, ensure_ascii=False, indent=1), encoding="utf-8")
    inv = load("investigations.json")
    for x in inv:
        f = x["url"] = f"{INV_DIR}/{slug(x)}.html"
        fixed = re.findall(r"Виправлено (\d\d)\.(\d\d)\.(\d{4})", x.get("text", ""))
        modified = "-".join(reversed(fixed[-1])) if fixed else ""
        srcs = x.get("sources") or []
        body = html.escape(x.get("text", ""))
        body = re.sub(r"\[F(\d+)\]", lambda m: f'<a href="{html.escape(srcs[int(m.group(1)) - 1])}" target="_blank" rel="noopener">[{m.group(1)}]</a>'
                      if 0 < int(m.group(1)) <= len(srcs) else m.group(0), body)
        body = "<p>" + body.replace("\n", "<br>") + "</p><h4>Джерела</h4><ol>" + "".join(
            f'<li><a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(u)}</a></li>' for u in srcs) + "</ol>"
        links = f'<a href="{html.escape(x["tg"])}" target="_blank" rel="noopener">Обговорити в Telegram →</a>' if x.get("tg") else ""
        article(f, '<a href="zvity.html">Розслідування</a>', "Розслідування", x.get("title", "Розслідування"), x.get("date", ""), body, links, "Article", modified)
        urls.append((build.SITE_URL + f, modified or x.get("date", "")[:10]))
    (DATA / "investigations.json").write_text(json.dumps(inv, ensure_ascii=False, indent=1), encoding="utf-8")

    # поради
    for f, t, d, short, parts in porady.PAGES:
        body = f"<p><b>Коротко:</b> {short}</p>" + "".join(f"<h2 style=\"font-size:22px;margin:26px 0 8px\">{h}</h2>{b}" for h, b in parts) + porady.SOURCES
        article(f, '<a href="porady.html">Поради</a>', "Поради", t, porady.DATE, body, "", "Article")
        urls.append((build.SITE_URL + f, porady.DATE))
    build.render("porady.html", "Поради: ваші права у спілкуванні з владою",
                 "Як подати запит на публічну інформацію, що робити, коли влада мовчить або відмовляє. Покрокові поради гільдії.",
                 build.page_hero("Поради", "Поради", "Як змусити владу відповісти", "Короткі покрокові відповіді зі статтями закону.")
                 + '<section><div class="wrap" style="max-width:900px"><div class="news-list">'
                 + "".join(teaser(f, t, porady.DATE, d) for f, t, d, *_ in porady.PAGES) + "</div></div></section>")

    # архів усіх новин і списки просто в HTML
    arch = archive()
    urls += [(build.SITE_URL + u, d[:10]) for d, _, u in arch]
    build.render("arkhiv.html", "Архів новин", "Усі правові новини Одеси та Півдня України, опубліковані гільдією.",
                 build.page_hero('<a href="novyny.html">Новини</a> / Архів', "Новини", "Архів новин", f"Усього публікацій: {len(arch)}.")
                 + '<section><div class="wrap" style="max-width:900px"><ul>'
                 + "".join(f'<li style="margin:8px 0"><small>{fmt_day(d)}</small> <a href="{u}">{html.escape(t)}</a></li>' for d, t, u in arch)
                 + "</ul></div></section>")
    strip = lambda h: re.sub(r"^\W{0,6}<b>.*?</b>\s*", "", h or "", count=1, flags=re.S)
    nt = [dict(url=n["url"], title=title_of(n.get("html")), date=n.get("date", ""), text=plain(strip(n.get("html")))) for n in news]
    it = [dict(url=x["url"], title=x.get("title", "Розслідування"), date=x.get("date", ""),
               text=plain(re.sub(r"^📌 ФАКТИ\s*—?\s*", "", x.get("text", "")))) for x in inv]
    cards = lambda xs, cls="news-card": "".join(teaser(x["url"], x["title"], x["date"], x["text"], cls) for x in xs)
    inject("novyny.html", "data-news", cards(nt))
    inject("index.html", "data-news", cards(nt[:3]))
    inject("zvity.html", "data-investigations", cards(it, "inv"))
    inject("dokumenty.html", "data-dk-list", "".join(
        f'<article class="dk-card" id="ppzg-{d["id"]}"><h3>{html.escape(d.get("subject") or "")}</h3><p>{html.escape(d.get("authority") or "")}, запит {fmt_day(d.get("sent"))}</p>'
        f'<p>{html.escape(d.get("summary") or "")}</p>' + "".join(f'<p><a href="{html.escape(f["url"])}">{html.escape(f["name"])}</a></p>' for f in d.get("files", [])) + "</article>"
        for d in load("documents.json")))
    res = load("results.json")
    inject("rezultaty.html", "data-rs-list", "".join(
        f'<article class="dk-card"><h3>{html.escape(r.get("subject") or "")}</h3><p>{html.escape(r.get("authority") or "")}, надіслано {fmt_day(r.get("sent"))}. {html.escape(r.get("status") or "")}</p>'
        f'<p>{html.escape(r.get("result") or "")}</p></article>' for r in (res.get("items", []) if res else [])))
    (ROOT / "feed.xml").write_text(rss(sorted(nt + it, key=lambda x: x["date"], reverse=True)[:40]), encoding="utf-8")
    (ROOT / "llms.txt").write_text(llms(it), encoding="utf-8")
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, d in urls:
        sm.append(f"<url><loc>{html.escape(u)}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {build.SITE_URL}sitemap.xml\n", encoding="utf-8")
    print(f"✓ сторінок новин: {len(news)}, розслідувань: {len(load('investigations.json'))}, у sitemap: {len(urls)}")


if __name__ == "__main__":
    main()
