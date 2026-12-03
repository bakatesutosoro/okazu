#!/usr/bin/env python3
"""DLsite / FC2 の検索結果からタイトルとURLを集めて works.json に保存する。"""
import html, json, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

BASE = ["純愛","ラブコメ","イチャラブ","甘々","ほのぼの","ツンデレ","ヤンデレ","クール","お姉さん","年上","人妻","熟女","ギャル","OL","秘書","ナース","アイドル","メイド","巫女","和服","チャイナ","スーツ","メガネ","黒髪","金髪","水着","コスプレ","巨乳","百合","ハーレム","温泉","旅行","ご当地","ファンタジー","異世界","エルフ","獣耳","サキュバス","ヴァンパイア","人外娘","和風","SF","ロボ","ホラー","ミステリー","コメディ","アクション","RPG","シミュレーション","育成","パズル","ADV","ローグライク","脱出"]
EXTRA = ["素人","ドラマ","貧乳","爆乳","巨尻","むっちり","スレンダー","褐色","色白","筋肉","ボーイッシュ","ポニテ","ツインテ","黒ギャル","ロング","同棲","不倫","年の差","先輩","後輩","上司","隣人","夫婦","新婚","マッサージ","エステ","混浴","旅館","撮影","配信","海","プール","田舎","夏","逆ナン","ナンパ","ハメ撮り","癒し","甘やかし","ドS","ドM","魔女","女騎士","姫","忍者","くノ一","悪魔","天使","オーク","スライム","吸血鬼","幽霊","猫耳","狐","鬼","ドラゴン","ロボ娘","アンドロイド","宇宙","異種族","ダークエルフ","経営","農場","探索","格闘","麻雀","カード","タワーディフェンス","ノベル","3D","VR","Live2D","放置","監禁","調教","怪異","劣等感","眼鏡","レズ","BL","催眠","洗脳"]
GENRES = list(dict.fromkeys(BASE + EXTRA))

UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"
WAIT = 1.5
MAX_PER_QUERY = 20
EXCL = re.compile(r"ロリ|ショタ|幼|児童|JK|JC|JS|ＪＫ|学園|生徒|小学|中学|高校|女子校|未成年", re.I)
fc2_warned = False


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
    global fc2_warned
    url = "https://adult.contents.fc2.com/search/?keyword=" + urllib.parse.quote(kw)
    page = get(url)
    out = {}
    for m in re.finditer(r'<a\s([^>]*href="[^"]*?/article/(\d+)/?"[^>]*)>(.*?)</a>', page, re.S | re.I):
        aid = m.group(2)
        title = attr(m.group(1), "title") or html.unescape(re.sub(r"<[^>]+>", "", m.group(3))).strip()
        if title and aid not in out:
            out[aid] = (title, "https://adult.contents.fc2.com/article/%s/" % aid)
    if not out and not fc2_warned:
        fc2_warned = True
        print("FC2: 0件（最初の検索） HTML長 =", len(page), "先頭 =", page[:200].replace("\n", " "))
    return list(out.values())[:MAX_PER_QUERY]


def main():
    works = {}
    stats = {"dl_game": 0, "dl_manga": 0, "fc_av": 0, "除外": 0}

    def add(title, url, site, typ, genre):
        if EXCL.search(title):
            stats["除外"] += 1
            return
        w = works.setdefault(url, {"title": title[:120], "url": url, "site": site, "type": typ, "genres": []})
        if genre not in w["genres"]:
            w["genres"].append(genre)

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

    print("ジャンル数:", len(GENRES), "/ 取得数(重複含む):", stats, "/ ユニーク:", len(works))
    if not works:
        print("0件のため works.json は更新しません")
        sys.exit(0)
    data = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "works": sorted(works.values(), key=lambda w: w["url"])}
    with open("works.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
