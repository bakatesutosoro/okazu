#!/usr/bin/env python3
"""DLsite / FC2 の検索結果からタイトルとURLを集めて works.json に保存する。"""
import html, json, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

GENRES = ["純愛","ラブコメ","イチャラブ","甘々","ほのぼの","ツンデレ","ヤンデレ","クール","お姉さん","年上","人妻","熟女","ギャル","OL","秘書","ナース","アイドル","メイド","巫女","和服","チャイナ","スーツ","メガネ","黒髪","金髪","水着","コスプレ","巨乳","百合","ハーレム","温泉","旅行","ご当地","ファンタジー","異世界","エルフ","獣耳","サキュバス","ヴァンパイア","人外娘","和風","SF","ロボ","ホラー","ミステリー","コメディ","アクション","RPG","シミュレーション","育成","パズル","ADV","ローグライク","脱出"]
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"
WAIT = 1.5
MAX_PER_QUERY = 20


def get(url, cookie=""):
    h = {"User-Agent": UA, "Accept-Language": "ja,en;q=0.8"}
    if cookie:
        h["Cookie"] = cookie
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        print("ERR", url, e)
        return ""


def attr(tag, name):
    m = re.search(name + r'="([^"]*)"', tag)
    return html.unescape(m.group(1)).strip() if m else ""


def dlsite(kw, cat):
    url = ("https://www.dlsite.com/maniax/fsr/=/language/jp/keyword/" + urllib.parse.quote(kw)
           + "/work_type_category%5B0%5D/" + cat + "/order%5B0%5D/trend/per_page/30/page/1")
    page = get(url, "adultchecked=1")
    out = {}
    for tag in re.findall(r"<a\s[^>]*>", page, re.I):
        m = re.search(r"/maniax/work/=/product_id/([A-Z]{2}\d+)", attr(tag, "href"))
        title = attr(tag, "title")
        if m and title and m.group(1) not in out:
            out[m.group(1)] = (title, "https://www.dlsite.com/maniax/work/=/product_id/%s.html" % m.group(1))
    return list(out.values())[:MAX_PER_QUERY]


def fc2(kw):
    url = "https://adult.contents.fc2.com/search/?keyword=" + urllib.parse.quote(kw)
    page = get(url)
    out = {}
    for m in re.finditer(r'<a\s([^>]*href="[^"]*?/article/(\d+)/?"[^>]*)>(.*?)</a>', page, re.S | re.I):
        aid = m.group(2)
        title = attr(m.group(1), "title") or html.unescape(re.sub(r"<[^>]+>", "", m.group(3))).strip()
        if title and aid not in out:
            out[aid] = (title, "https://adult.contents.fc2.com/article/%s/" % aid)
    return list(out.values())[:MAX_PER_QUERY]


def main():
    works = {}

    def add(title, url, site, typ, genre):
        w = works.setdefault(url, {"title": title[:120], "url": url, "site": site, "type": typ, "genres": []})
        if genre not in w["genres"]:
            w["genres"].append(genre)

    stats = {"dl_game": 0, "dl_manga": 0, "fc_av": 0}
    for g in GENRES:
        for cat, typ in (("game", "game"), ("comic", "manga")):
            for t, u in dlsite(g, cat):
                add(t, u, "dl", typ, g)
                stats["dl_" + typ] += 1
            time.sleep(WAIT)
        for t, u in fc2(g):
            add(t, u, "fc", "av", g)
            stats["fc_av"] += 1
        time.sleep(WAIT)

    print("取得数(重複含む):", stats, "/ ユニーク:", len(works))
    if not works:
        print("0件のため works.json は更新しません")
        sys.exit(0)
    data = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "works": sorted(works.values(), key=lambda w: w["url"])}
    with open("works.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
