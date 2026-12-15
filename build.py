#!/usr/bin/env python3
"""THE GLOBAL FRONT PAGE static site generator.

Reads data/articles.json, writes index.html next to this script.
Idempotent: same input -> byte-identical output (no timestamps of its own;
the edition label comes from the data file).

Cron worker flow (every 30 min):
  1. fetch news, update data/articles.json (stories/briefs, edition label)
  2. python3 build.py
  3. git add -A && git commit && git push   (GitHub Pages serves main)
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# 25 languages in approximate speaker-population order.
# code, autonym, english name, rtl, UI strings (missing keys fall back to English)
LANGS = [
    ("en", "English", "English", False, {}),
    ("zh", "中文", "Chinese (Mandarin)", False,
     {"tagline": "世界各地的热门新闻，用你的语言呈现", "briefs": "简讯", "sources": "来源",
      "all": "全部地区", "choose": "选择你的语言", "continue": "继续使用 English",
      "search": "搜索语言", "updated": "更新"}),
    ("hi", "हिन्दी", "Hindi", False,
     {"tagline": "हर देश की चर्चित खबरें, आपकी भाषा में", "briefs": "संक्षिप्त खबरें",
      "sources": "स्रोत", "all": "सभी क्षेत्र", "choose": "अपनी भाषा चुनें",
      "continue": "English में जारी रखें", "search": "भाषा खोजें", "updated": "अपडेट"}),
    ("es", "Español", "Spanish", False,
     {"tagline": "Las noticias de cada país, en tu idioma", "briefs": "Breves",
      "sources": "Fuentes", "all": "Todas las regiones", "choose": "Elige tu idioma",
      "continue": "Continuar en English", "search": "Buscar idioma", "updated": "Actualizado"}),
    ("ar", "العربية", "Arabic", True,
     {"tagline": "أخبار كل بلد، بلغتك", "briefs": "موجز", "sources": "المصادر",
      "all": "كل المناطق", "choose": "اختر لغتك", "continue": "المتابعة بالإنجليزية",
      "search": "ابحث عن لغة", "updated": "آخر تحديث"}),
    ("fr", "Français", "French", False,
     {"tagline": "Les nouvelles de chaque pays, dans votre langue", "briefs": "Brèves",
      "sources": "Sources", "all": "Toutes les régions", "choose": "Choisissez votre langue",
      "continue": "Continuer en English", "search": "Rechercher une langue", "updated": "Mis à jour"}),
    ("bn", "বাংলা", "Bengali", False,
     {"tagline": "প্রতিটি দেশের আলোচিত খবর, আপনার ভাষায়", "briefs": "সংক্ষিপ্ত",
      "sources": "সূত্র", "all": "সব অঞ্চল", "choose": "আপনার ভাষা বেছে নিন",
      "continue": "English-এ চালিয়ে যান", "search": "ভাষা খুঁজুন", "updated": "হালনাগাদ"}),
    ("pt", "Português", "Portuguese", False,
     {"tagline": "As notícias de cada país, no seu idioma", "briefs": "Breves",
      "sources": "Fontes", "all": "Todas as regiões", "choose": "Escolha seu idioma",
      "continue": "Continuar em English", "search": "Buscar idioma", "updated": "Atualizado"}),
    ("ru", "Русский", "Russian", False,
     {"tagline": "Главные новости каждой страны — на вашем языке", "briefs": "Коротко",
      "sources": "Источники", "all": "Все регионы", "choose": "Выберите язык",
      "continue": "Продолжить на English", "search": "Поиск языка", "updated": "Обновлено"}),
    ("ur", "اردو", "Urdu", True,
     {"tagline": "ہر ملک کی خبریں، آپ کی زبان میں", "briefs": "مختصر خبریں",
      "sources": "ذرائع", "all": "تمام علاقے", "choose": "اپنی زبان منتخب کریں",
      "continue": "English میں جاری رکھیں", "search": "زبان تلاش کریں", "updated": "اپ ڈیٹ"}),
    ("id", "Bahasa Indonesia", "Indonesian", False,
     {"tagline": "Berita trending dari setiap negara, dalam bahasa Anda", "briefs": "Singkat",
      "sources": "Sumber", "all": "Semua wilayah", "choose": "Pilih bahasa Anda",
      "continue": "Lanjut dalam English", "search": "Cari bahasa", "updated": "Diperbarui"}),
    ("de", "Deutsch", "German", False,
     {"tagline": "Die Schlagzeilen jedes Landes, in Ihrer Sprache", "briefs": "Kurz gemeldet",
      "sources": "Quellen", "all": "Alle Regionen", "choose": "Wählen Sie Ihre Sprache",
      "continue": "Auf English fortfahren", "search": "Sprache suchen", "updated": "Aktualisiert"}),
    ("ja", "日本語", "Japanese", False,
     {"tagline": "世界各国の今を、あなたの言語で", "briefs": "短報", "sources": "出典",
      "all": "全地域", "choose": "言語を選んでください", "continue": "Englishで続ける",
      "search": "言語を検索", "updated": "更新"}),
    ("pcm", "Naijá", "Nigerian Pidgin", False, {}),
    ("mr", "मराठी", "Marathi", False,
     {"tagline": "प्रत्येक देशाच्या चर्चेतील बातम्या, तुमच्या भाषेत", "briefs": "थोडक्यात",
      "sources": "स्रोत", "all": "सर्व प्रदेश", "choose": "तुमची भाषा निवडा",
      "continue": "English मध्ये सुरू ठेवा", "search": "भाषा शोधा", "updated": "अद्ययावत"}),
    ("te", "తెలుగు", "Telugu", False,
     {"tagline": "ప్రతి దేశ వార్తలు, మీ భాషలో", "briefs": "సంక్షిప్తం", "sources": "మూలాలు",
      "all": "అన్ని ప్రాంతాలు", "choose": "మీ భాషను ఎంచుకోండి",
      "continue": "English లో కొనసాగించండి", "search": "భాషను వెతకండి", "updated": "నవీకరించబడింది"}),
    ("tr", "Türkçe", "Turkish", False,
     {"tagline": "Her ülkenin gündemi, sizin dilinizde", "briefs": "Kısa haberler",
      "sources": "Kaynaklar", "all": "Tüm bölgeler", "choose": "Dilinizi seçin",
      "continue": "English ile devam et", "search": "Dil ara", "updated": "Güncellendi"}),
    ("ta", "தமிழ்", "Tamil", False,
     {"tagline": "ஒவ்வொரு நாட்டின் செய்திகள், உங்கள் மொழியில்", "briefs": "சுருக்கம்",
      "sources": "ஆதாரங்கள்", "all": "அனைத்து பகுதிகள்", "choose": "உங்கள் மொழியைத் தேர்வு செய்க",
      "continue": "English இல் தொடரவும்", "search": "மொழியைத் தேடுக", "updated": "புதுப்பிக்கப்பட்டது"}),
    ("yue", "粵語", "Cantonese", False,
     {"tagline": "世界各地嘅熱門新聞，用你嘅語言", "briefs": "簡訊", "sources": "來源",
      "all": "全部地區", "choose": "揀你嘅語言", "continue": "用 English 繼續",
      "search": "搜尋語言", "updated": "更新"}),
    ("vi", "Tiếng Việt", "Vietnamese", False,
     {"tagline": "Tin tức của mọi quốc gia, bằng ngôn ngữ của bạn", "briefs": "Tin ngắn",
      "sources": "Nguồn", "all": "Tất cả khu vực", "choose": "Chọn ngôn ngữ của bạn",
      "continue": "Tiếp tục bằng English", "search": "Tìm ngôn ngữ", "updated": "Cập nhật"}),
    ("tl", "Tagalog", "Tagalog", False,
     {"tagline": "Balita mula sa bawat bansa, sa iyong wika", "briefs": "Maikling balita",
      "sources": "Mga sanggunian", "all": "Lahat ng rehiyon", "choose": "Piliin ang iyong wika",
      "continue": "Magpatuloy sa English", "search": "Maghanap ng wika", "updated": "Na-update"}),
    ("ko", "한국어", "Korean", False,
     {"tagline": "세계 각국의 지금을, 당신의 언어로", "briefs": "단신", "sources": "출처",
      "all": "전체 지역", "choose": "언어를 선택하세요", "continue": "English로 계속",
      "search": "언어 검색", "updated": "업데이트"}),
    ("fa", "فارسی", "Persian", True,
     {"tagline": "اخبار هر کشور، به زبان شما", "briefs": "کوتاه", "sources": "منابع",
      "all": "همه مناطق", "choose": "زبان خود را انتخاب کنید",
      "continue": "ادامه به English", "search": "جستجوی زبان", "updated": "به‌روزرسانی"}),
    ("ha", "Hausa", "Hausa", False,
     {"tagline": "Labaran kowace ƙasa, a harshenka", "briefs": "Taƙaitaccen labari",
      "sources": "Tushe", "all": "Duk yankuna", "choose": "Zaɓi harshenka",
      "continue": "Ci gaba da English", "search": "Nemi harshe", "updated": "An sabunta"}),
    ("sw", "Kiswahili", "Swahili", False,
     {"tagline": "Habari za kila nchi, kwa lugha yako", "briefs": "Habari fupi",
      "sources": "Vyanzo", "all": "Mikoa yote", "choose": "Chagua lugha yako",
      "continue": "Endelea kwa English", "search": "Tafuta lugha", "updated": "Imesasishwa"}),
]

UI_EN = {
    "tagline": "Trending stories from every country, in your language",
    "briefs": "Briefs", "sources": "Sources", "all": "All regions",
    "choose": "Choose your language", "continue": "Continue in English",
    "search": "Search languages", "updated": "Updated",
    "world_news": "World news, in your language.",
    "key": "CONFIRMED = verified by multiple outlets · OFFICIAL = stated by an authority, "
           "attributed as such · REPORTED = carried by the wires · CLAIM = one side's account, "
           "labelled as such · ONGOING = still unfolding. Claims are attributed, not stated as fact.",
}

REGION_COLORS = {
    "Asia": "#0e7c86", "Middle East": "#b7791f", "Europe": "#274690",
    "Africa": "#a63d2a", "Americas": "#2e6b34", "Oceania": "#6b3fa0",
}


def esc(s):
    return html.escape(str(s), quote=True)


def build():
    with open(os.path.join(HERE, "data", "articles.json"), encoding="utf-8") as f:
        data = json.load(f)
    stories = data.get("stories", [])
    briefs = data.get("briefs", [])
    regions = sorted({s["region"] for s in stories + briefs})

    ui = {}
    for code, autonym, name, rtl, strings in LANGS:
        merged = dict(UI_EN)
        merged.update(strings)
        ui[code] = {"autonym": autonym, "name": name, "rtl": rtl, "ui": merged}

    payload = {"edition": data.get("edition", ""), "stories": stories,
               "briefs": briefs, "regions": regions, "langs": ui,
               "regionColors": REGION_COLORS}
    payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True)

    page = TEMPLATE.replace("__PAYLOAD__", payload_json)
    page = page.replace("__EDITION__", esc(data.get("edition", "")))
    out = os.path.join(HERE, "index.html")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    base = "https://moka1121jp.github.io/global-front-page/"
    items = []
    for st in stories:
        hl = (st.get("headline") or {}).get("en", "")
        sm = (st.get("summary") or {}).get("en", "")
        link = base + "#story-" + str(st.get("id", ""))
        items.append("<item><title>" + esc(hl) + "</title><link>" + esc(link) +
                     "</link><guid>" + esc(link) + "</guid><description>" +
                     esc(sm) + "</description><category>" + esc(st.get("region", "")) +
                     "</category></item>")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            "<title>THE GLOBAL FRONT PAGE</title><link>" + base + "</link>"
            "<description>Trending stories from every country, translated into your language.</description>"
            + "".join(items) + "</channel></rss>\n")
    with open(os.path.join(HERE, "feed.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(feed)
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               "<url><loc>" + base + "</loc><changefreq>hourly</changefreq></url></urlset>\n")
    with open(os.path.join(HERE, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(sitemap)
    with open(os.path.join(HERE, "robots.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("User-agent: *\nAllow: /\nSitemap: " + base + "sitemap.xml\n")
    print(f"index.html written: {len(stories)} stories, {len(briefs)} briefs, "
          f"{len(regions)} regions, {len(LANGS)} languages, edition {data.get('edition','')}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>THE GLOBAL FRONT PAGE — World news, in your language</title>
<meta name="description" content="Trending stories from every country, translated into your language. Sources and confidence tags on every story.">
<link rel="canonical" href="https://moka1121jp.github.io/global-front-page/">
<link rel="alternate" type="application/rss+xml" title="THE GLOBAL FRONT PAGE" href="https://moka1121jp.github.io/global-front-page/feed.xml">
<meta property="og:type" content="website">
<meta property="og:site_name" content="THE GLOBAL FRONT PAGE">
<meta property="og:title" content="THE GLOBAL FRONT PAGE — World news, in your language">
<meta property="og:description" content="Trending stories from every country, translated into your language. Sources and confidence tags on every story.">
<meta property="og:url" content="https://moka1121jp.github.io/global-front-page/">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="THE GLOBAL FRONT PAGE — World news, in your language">
<meta name="twitter:description" content="Trending stories from every country, translated into your language. Sources and confidence tags on every story.">
<style>
:root{--ink:#14161c;--paper:#f7f4ec;--accent:#b3231b;--navy:#1a2340;--muted:#5b5f6a;--card:#fffdf7;--line:#ddd6c4}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:Georgia,'Times New Roman',serif}
a{color:inherit}
#langbar{position:sticky;top:0;z-index:50;background:var(--navy);color:#fff;display:flex;align-items:center;gap:.6rem;padding:.5rem .9rem;font-family:system-ui,sans-serif}
#langbar .globe{font-size:1.3rem}
#langbar select{font-size:1.05rem;padding:.45rem .6rem;border-radius:.5rem;border:2px solid #fff;background:#fff;color:var(--navy);max-width:60vw}
#langbar .cur{font-weight:700}
header{text-align:center;padding:1.6rem 1rem .6rem;border-bottom:4px double var(--ink);margin:0 1rem}
header h1{margin:0;font-size:clamp(2rem,7vw,4.2rem);letter-spacing:.04em;line-height:1.05}
#tagline{font-style:italic;color:var(--muted);margin:.4rem 0 0;font-size:clamp(1rem,2.6vw,1.25rem)}
#edition{font-family:system-ui,sans-serif;color:var(--muted);font-size:.9rem;margin:.5rem 0 .8rem}
#filters{display:flex;flex-wrap:wrap;gap:.5rem;justify-content:center;padding:1rem;font-family:system-ui,sans-serif}
#filters button{font-size:1rem;padding:.55rem 1.1rem;border-radius:999px;border:2px solid var(--navy);background:transparent;cursor:pointer}
#filters button.on{background:var(--navy);color:#fff}
main{max-width:1200px;margin:0 auto;padding:0 1rem 2rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:1rem}
.card{background:var(--card);border:1px solid var(--line);border-top:6px solid var(--navy);border-radius:.4rem;padding:1rem 1.1rem}
.card .meta{font-family:system-ui,sans-serif;font-size:.8rem;color:var(--muted);display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}
.tag{font-weight:800;color:var(--accent);letter-spacing:.03em}
.region{font-weight:700;text-transform:uppercase;letter-spacing:.05em}
.card h2{font-size:1.35rem;line-height:1.25;margin:.5rem 0}
.card p{line-height:1.55;margin:.4rem 0}
.src{font-family:system-ui,sans-serif;font-size:.82rem;color:var(--muted);border-top:1px solid var(--line);padding-top:.5rem;margin-top:.7rem}
h2.section{font-size:1.8rem;border-bottom:3px solid var(--ink);padding-bottom:.3rem;margin:2rem 0 1rem}
.brief{background:var(--card);border:1px solid var(--line);border-left:6px solid var(--navy);border-radius:.3rem;padding:.7rem 1rem;margin-bottom:.6rem}
.brief .meta{font-family:system-ui,sans-serif;font-size:.78rem;color:var(--muted)}
.brief .hl{font-size:1.05rem;line-height:1.4}
footer{max-width:1200px;margin:0 auto;padding:1rem;border-top:4px double var(--ink);font-family:system-ui,sans-serif;font-size:.88rem;color:var(--muted);line-height:1.6}
#entrance{position:fixed;inset:0;background:var(--paper);z-index:100;overflow:auto;padding:2rem 1rem;text-align:center}
#entrance h1{font-size:clamp(1.8rem,6vw,3.4rem);margin:.2rem 0}
#entrance .sub{font-size:clamp(1.1rem,3vw,1.5rem);margin:.6rem 0}
#entrance .sub2{color:var(--muted);line-height:1.7}
#entrance input{font-size:1.1rem;padding:.7rem 1rem;width:min(480px,90vw);border:2px solid var(--navy);border-radius:.6rem;margin:1rem 0}
.langgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:.7rem;max-width:1000px;margin:0 auto}
.langgrid button{font-size:1.35rem;padding:1rem .6rem;border:2px solid var(--navy);border-radius:.8rem;background:#fff;cursor:pointer;font-family:inherit}
.langgrid button small{display:block;font-size:.8rem;color:var(--muted);font-family:system-ui,sans-serif;margin-top:.25rem}
#continueBtn{margin-top:1.4rem;font-size:1.2rem;padding:.9rem 2rem;border:none;border-radius:.8rem;background:var(--accent);color:#fff;cursor:pointer}
[dir=rtl] .card,[dir=rtl] .brief{text-align:right}
</style>
</head>
<body>
<div id="entrance" hidden>
  <h1>THE GLOBAL FRONT PAGE</h1>
  <div class="sub">World news, in your language.</div>
  <div class="sub2">世界各国のニュースを、あなたの言語で。<br>世界各地的新闻，用你的语言。<br>हर देश की खबरें, आपकी भाषा में।<br>Las noticias de cada país, en tu idioma.<br>As notícias de cada país, no seu idioma.<br>أخبار كل بلد، بلغتك.</div>
  <div><input id="langSearch" type="search" placeholder="Search languages / 言語を検索"></div>
  <div class="langgrid" id="langGrid"></div>
  <button id="continueBtn">Continue in English</button>
</div>

<div id="langbar">
  <span class="globe" aria-hidden="true">🌐</span>
  <span class="cur" id="curLang"></span>
  <select id="langSelect" aria-label="Language"></select>
</div>

<header>
  <h1>THE GLOBAL FRONT PAGE</h1>
  <p id="tagline"></p>
  <p id="edition"></p>
</header>

<nav id="filters"></nav>
<main>
  <div class="grid" id="stories"></div>
  <h2 class="section" id="briefsTitle"></h2>
  <div id="briefs"></div>
</main>
<footer><p id="confKey"></p></footer>

<script>
const DATA = __PAYLOAD__;
let lang = localStorage.getItem('gfp-lang') || 'en';
if (!DATA.langs[lang]) lang = 'en';
let region = '';

function t(obj){ return (obj && (obj[lang] || obj.en)) || ''; }
function ui(){ return DATA.langs[lang].ui; }

function render(){
  const L = DATA.langs[lang];
  document.documentElement.lang = lang;
  document.documentElement.dir = L.rtl ? 'rtl' : 'ltr';
  document.getElementById('curLang').textContent = L.autonym;
  document.getElementById('tagline').textContent = ui().tagline;
  document.getElementById('edition').textContent = ui().updated + ': ' + DATA.edition +
    ' · ' + DATA.stories.length + ' stories · ' + DATA.briefs.length + ' briefs · ' +
    DATA.regions.length + ' regions';
  document.getElementById('briefsTitle').textContent = ui().briefs;
  document.getElementById('confKey').textContent = ui().key;

  const sel = document.getElementById('langSelect');
  sel.innerHTML = '';
  Object.keys(DATA.langs).forEach(function(code){
    const o = document.createElement('option');
    o.value = code;
    o.textContent = DATA.langs[code].autonym + ' — ' + DATA.langs[code].name;
    if (code === lang) o.selected = true;
    sel.appendChild(o);
  });

  const nav = document.getElementById('filters');
  nav.innerHTML = '';
  [''].concat(DATA.regions).forEach(function(r){
    const b = document.createElement('button');
    b.textContent = r || ui().all;
    if (r === region) b.className = 'on';
    b.onclick = function(){ region = r; render(); };
    nav.appendChild(b);
  });

  const grid = document.getElementById('stories');
  grid.innerHTML = '';
  DATA.stories.filter(function(s){ return !region || s.region === region; }).forEach(function(s){
    const d = document.createElement('article');
    d.className = 'card';
    d.id = 'story-' + s.id;
    d.style.borderTopColor = DATA.regionColors[s.region] || '#1a2340';
    d.innerHTML = '<div class="meta"><span class="region"></span><span class="place"></span>' +
      '<span class="date"></span><span class="tag"></span></div><h2></h2><p></p>' +
      '<div class="src"></div>';
    d.querySelector('.region').textContent = s.region;
    d.querySelector('.region').style.color = DATA.regionColors[s.region] || '';
    d.querySelector('.place').textContent = s.place + ' · ' + (s.field || '');
    d.querySelector('.date').textContent = s.date;
    d.querySelector('.tag').textContent = s.tag;
    d.querySelector('h2').textContent = t(s.headline);
    d.querySelector('p').textContent = t(s.summary);
    d.querySelector('.src').textContent = ui().sources + ': ' + (s.sources || []).join(' · ');
    grid.appendChild(d);
  });

  const bl = document.getElementById('briefs');
  bl.innerHTML = '';
  DATA.briefs.filter(function(s){ return !region || s.region === region; }).forEach(function(s){
    const d = document.createElement('div');
    d.className = 'brief';
    d.style.borderLeftColor = DATA.regionColors[s.region] || '#1a2340';
    d.innerHTML = '<div class="meta"><span class="region"></span> <span class="place"></span> ' +
      '<span class="date"></span> <span class="tag"></span></div><div class="hl"></div>' +
      '<div class="src"></div>';
    d.querySelector('.region').textContent = s.region;
    d.querySelector('.place').textContent = s.place;
    d.querySelector('.date').textContent = s.date;
    d.querySelector('.tag').textContent = s.tag;
    d.querySelector('.hl').textContent = t(s.headline);
    d.querySelector('.src').textContent = ui().sources + ': ' + (s.sources || []).join(' · ');
    bl.appendChild(d);
  });
}

function setLang(code){
  lang = code;
  localStorage.setItem('gfp-lang', code);
  document.getElementById('entrance').hidden = true;
  render();
}

document.getElementById('langSelect').addEventListener('change', function(e){ setLang(e.target.value); });
document.getElementById('continueBtn').addEventListener('click', function(){ setLang('en'); });

const grid = document.getElementById('langGrid');
Object.keys(DATA.langs).forEach(function(code){
  const b = document.createElement('button');
  b.dataset.search = (DATA.langs[code].autonym + ' ' + DATA.langs[code].name).toLowerCase();
  b.innerHTML = '';
  b.appendChild(document.createTextNode(DATA.langs[code].autonym));
  const sm = document.createElement('small');
  sm.textContent = DATA.langs[code].name;
  b.appendChild(sm);
  b.onclick = function(){ setLang(code); };
  grid.appendChild(b);
});
document.getElementById('langSearch').addEventListener('input', function(e){
  const q = e.target.value.toLowerCase();
  grid.querySelectorAll('button').forEach(function(b){
    b.style.display = b.dataset.search.indexOf(q) >= 0 ? '' : 'none';
  });
});

if (!localStorage.getItem('gfp-lang')) {
  document.getElementById('entrance').hidden = false;
}
render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
