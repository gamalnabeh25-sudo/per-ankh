"""Build data/sites/<site>.json for the Giza plateau and Beni Hasan pages.

Content comes from two measured sources only:
  1. what the current site pages already carry, with its citations
     (extracted to /tmp/legacy.json by extract_legacy.py);
  2. the Ministry of Tourism and Antiquities pages fetched into
     /tmp/f1.json and /tmp/f2.json, quoted as the Ministry's own text.
Nothing is written that no source says.
"""
import json
import re

LEG = json.load(open("/tmp/legacy.json"))
MIN = {}
for f in ("/tmp/f1.json", "/tmp/f2.json", "/tmp/f3.json"):
    for p in json.load(open(f)):
        MIN[p["url"]] = p["text"]

BAD_LINE = re.compile(
    r"^(الأحد|الإثنين|الثلاثاء|الأربعاء|الخميس|الجمعة|السبت|من|إلى|الموقع|أسعار التذاكر|جميع حقوق)")


def ministry(url):
    out = []
    for line in MIN[url].split("\n"):
        l = line.strip()
        if not l or l.startswith("#") or l.startswith("!") or l.startswith("**"):
            continue
        if BAD_LINE.match(l):
            continue
        if re.search(r"ج\. ?م|صباحا|مساء|الساعة", l):
            continue
        if len(l) < 60:
            continue
        out.append(re.sub(r"\s+", " ", l))
    return out


M = {
    "giza": ministry("https://egymonuments.gov.eg/ar/archaeological-sites/giza-plateau/"),
    "khufu": ministry("https://egymonuments.gov.eg/ar/monuments/the-great-pyramid/"),
    "khafre": ministry("https://egymonuments.gov.eg/ar/monuments/pyramid-complex-of-khafre-khefren/"),
    "menkaure": ministry("https://egymonuments.gov.eg/ar/monuments/pyramid-complex-of-menkaure/"),
    "sphinx": ministry("https://egymonuments.gov.eg/ar/monuments/the-great-sphinx/"),
    "cemetery": ministry("https://egymonuments.gov.eg/ar/monuments/eastern-and-western-cemeteries/"),
    "bh": ministry("https://egymonuments.gov.eg/ar/archaeological-sites/beni-hasan/"),
    "khnumhotep": ministry("https://egymonuments.gov.eg/ar/monuments/the-tomb-of-khnumhotep-ii"),
    "amenemhat": ministry("https://egymonuments.gov.eg/ar/monuments/the-tomb-of-amenemhat"),
    "khety": ministry("https://egymonuments.gov.eg/ar/monuments/the-tomb-of-khety"),
    "workers": ministry("https://egymonuments.gov.eg/ar/monuments/workers-town-and-cemetery/"),
    "baqet": ministry("https://egymonuments.gov.eg/ar/monuments/the-tomb-of-baqet-iii"),
}

MIN_URL = {
    "giza": ("https://egymonuments.gov.eg/ar/archaeological-sites/giza-plateau/", "وزارة السياحة والآثار، «هضبة الجيزة»"),
    "khufu": ("https://egymonuments.gov.eg/ar/monuments/the-great-pyramid/", "وزارة السياحة والآثار، «الهرم الأكبر»"),
    "khafre": ("https://egymonuments.gov.eg/ar/monuments/pyramid-complex-of-khafre-khefren/", "وزارة السياحة والآثار، «هرم خفرع»"),
    "menkaure": ("https://egymonuments.gov.eg/ar/monuments/pyramid-complex-of-menkaure/", "وزارة السياحة والآثار، «المجموعة الهرمية للملك منكاورع»"),
    "sphinx": ("https://egymonuments.gov.eg/ar/monuments/the-great-sphinx/", "وزارة السياحة والآثار، «أبو الهول»"),
    "cemetery": ("https://egymonuments.gov.eg/ar/monuments/eastern-and-western-cemeteries/", "وزارة السياحة والآثار، «الجبانتان الشرقية والغربية»"),
    "bh": ("https://egymonuments.gov.eg/ar/archaeological-sites/beni-hasan/", "وزارة السياحة والآثار، «بني حسن»"),
    "khnumhotep": ("https://egymonuments.gov.eg/ar/monuments/the-tomb-of-khnumhotep-ii", "وزارة السياحة والآثار، «مقبرة خنوم حتب الثاني»"),
    "amenemhat": ("https://egymonuments.gov.eg/ar/monuments/the-tomb-of-amenemhat", "وزارة السياحة والآثار، «مقبرة أمنمحات»"),
    "khety": ("https://egymonuments.gov.eg/ar/monuments/the-tomb-of-khety", "وزارة السياحة والآثار، «مقبرة خيتي»"),
    "workers": ("https://egymonuments.gov.eg/ar/monuments/workers-town-and-cemetery/", "وزارة السياحة والآثار، «جبانة ومدينة العمال بناة الأهرام»"),
    "baqet": ("https://egymonuments.gov.eg/ar/monuments/the-tomb-of-baqet-iii", "وزارة السياحة والآثار، «مقبرة باقت الثالث»"),
}

BOOKS = {
    "nour": ("عبد الحليم نور الدين، آثار وحضارة مصر القديمة، الجزء الأول، ص211",
             "https://archive.org/details/AAlexandrina-117303"),
    "saleh": ("عبد العزيز صالح، الشرق الأدنى القديم، الجزء الأول: مصر والعراق، ص166",
              "https://archive.org/details/20210510_20210510_0037"),
    "selim": ("سليم حسن، موسوعة مصر القديمة، الجزء الأول، ص146، 324",
              "https://archive.org/details/20201104_20201104_1559"),
}


class Sources:
    def __init__(self):
        self.items = []
        self.index = {}

    def add(self, key, cit, meta="", url="", lang="arabic"):
        if key in self.index:
            return self.index[key]
        self.items.append({"n": len(self.items) + 1, "lang": lang, "cit": cit, "meta": meta, "url": url})
        self.index[key] = len(self.items)
        return self.index[key]

    def ordered(self):
        """Arabic sources first, then foreign, renumbered."""
        ar = [s for s in self.items if s["lang"] == "arabic"]
        fo = [s for s in self.items if s["lang"] != "arabic"]
        remap = {}
        out = []
        for i, s in enumerate(ar + fo, 1):
            remap[s["n"]] = i
            s2 = dict(s)
            s2["n"] = i
            out.append(s2)
        return out, remap


def site_section(lst, sid):
    for s in lst:
        if s["id"] == sid:
            return s
    raise KeyError(sid)


def plain_para(t, refs, badge="موثّق"):
    return {"t": t, "refs": refs, "badge": badge}


def build(site_id, title, title_en, sub, facts, sections, src, gaps, about, hero):
    ordered, remap = src.ordered()

    def fix_refs(r):
        return [remap[x] for x in r]

    for sec in sections:
        for b in sec.get("blocks", []):
            for p in b["paras"]:
                p["refs"] = fix_refs(p["refs"])
    return {
        "schema": "per-ankh/site-page/1",
        "site_id": site_id,
        "title_ar": title,
        "title_en": title_en,
        "sub": sub,
        "facts": facts,
        "hero": hero,
        "sections": sections,
        "sources": ordered,
        "gaps": gaps,
        "about": about,
    }


def tomb_section(tomb_key, src, title_override=None, badge="موثّق"):
    t = LEG["tombs"][tomb_key]
    # local sources of this tomb record -> global numbering
    local = {}
    for s in t["sources"]:
        lang = "foreign" if re.search(r"[A-Za-z]{4,}", s["cit"][:40]) and not re.search(r"[\u0600-\u06FF]", s["cit"][:40]) else "arabic"
        local[s["n"]] = src.add("t:" + (s["url"] or s["cit"]), s["cit"], s["meta"], s["url"], lang)
    blocks = []
    lead = t["lead"]
    blocks.append({"h3": "صاحب المقبرة وما فيها", "paras": [plain_para(lead, [local[n] for n in sorted(local)][:1] if local else [])]})
    for s in t["sections"]:
        paras = [plain_para(p["text"], [local[n] for n in p["refs"] if n in local]) for p in s["paras"]]
        blocks.append({"h3": s["title"], "paras": paras})
    return {
        "id": "tomb-" + tomb_key.split("/")[1],
        "kind": "tomb",
        "title": title_override or t["title"],
        "kicker": t["num"],
        "sub": (t["sub"][:95] + "…") if len(t.get("sub", "")) > 95 else t.get("sub", ""),
        "badge": badge,
        "facts": t["facts"],
        "blocks": blocks,
        "link": {"href": "/sites/" + tomb_key + "/", "text": "صفحة المقبرة كاملة"},
    }


# ---------------------------------------------------------------- GIZA
def giza():
    src = Sources()
    m_giza = src.add("m:giza", MIN_URL["giza"][1], "صفحة الموقع الرسمي", MIN_URL["giza"][0])
    m_khufu = src.add("m:khufu", MIN_URL["khufu"][1], "صفحة الأثر الرسمية", MIN_URL["khufu"][0])
    m_khafre = src.add("m:khafre", MIN_URL["khafre"][1], "صفحة الأثر الرسمية", MIN_URL["khafre"][0])
    m_menkaure = src.add("m:menkaure", MIN_URL["menkaure"][1], "صفحة الأثر الرسمية", MIN_URL["menkaure"][0])
    m_sphinx = src.add("m:sphinx", MIN_URL["sphinx"][1], "صفحة الأثر الرسمية", MIN_URL["sphinx"][0])
    m_cem = src.add("m:cemetery", MIN_URL["cemetery"][1], "صفحة الأثر الرسمية", MIN_URL["cemetery"][0])
    m_workers = src.add("m:workers", MIN_URL["workers"][1], "صفحة الأثر الرسمية", MIN_URL["workers"][0])
    b_nour = src.add("b:nour", BOOKS["nour"][0], "نسخة الكتاب على archive.org", BOOKS["nour"][1])
    b_saleh = src.add("b:saleh", BOOKS["saleh"][0], "نسخة الكتاب على archive.org", BOOKS["saleh"][1])
    b_selim = src.add("b:selim", BOOKS["selim"][0], "نسخة الكتاب على archive.org", BOOKS["selim"][1])

    s1 = site_section(LEG["sites"]["01-hdbh-algyzh"], "s1")
    s2 = site_section(LEG["sites"]["01-hdbh-algyzh"], "s2")
    s3 = site_section(LEG["sites"]["01-hdbh-algyzh"], "s3")
    s4 = site_section(LEG["sites"]["01-hdbh-algyzh"], "s4")
    s5 = site_section(LEG["sites"]["01-hdbh-algyzh"], "s5")
    intro = site_section(LEG["sites"]["01-hdbh-algyzh"], "tombs")

    secs = []
    secs.append({
        "id": "plateau", "title": "الهضبة والجبانة الملكية", "badge": "موثّق",
        "blocks": [{"h3": "ما تضمه الهضبة", "paras": [plain_para(p, [m_giza]) for p in M["giza"]]}],
    })
    secs.append({
        "id": "khufu", "title": "الهرم الأكبر", "badge": "موثّق",
        "blocks": [
            {"h3": "وصف عبد الحليم نور الدين",
             "paras": [plain_para(s1["paras"][0]["text"], [b_nour])],
             "notes": [p["text"] for p in s1["paras"] if p["note"] and not p["text"].startswith("المصدر")]},
            {"h3": "ما يضيفه عبد العزيز صالح عن عهد خوفو",
             "paras": [plain_para(s2["paras"][0]["text"], [b_saleh])]},
            {"h3": "وصف وزارة السياحة والآثار", "paras": [plain_para(p, [m_khufu]) for p in M["khufu"]]},
        ],
    })
    secs.append({"id": "khafre", "title": "هرم خفرع", "badge": "موثّق",
                 "blocks": [{"h3": "الهرم وموضعه", "paras": [plain_para(p, [m_khafre]) for p in M["khafre"][:1]]}]})
    secs.append({"id": "temples", "title": "المعبد الجنائزي ومعبد الوادي", "badge": "موثّق",
                 "blocks": [{"h3": "معبدا خفرع", "paras": [plain_para(p, [m_khafre]) for p in M["khafre"][1:]]}]})
    secs.append({"id": "menkaure", "title": "هرم منكاورع ومجموعته", "badge": "موثّق",
                 "blocks": [{"h3": "المجموعة الهرمية", "paras": [plain_para(p, [m_menkaure]) for p in M["menkaure"][:2]]}]})
    secs.append({"id": "queens", "title": "أهرام الملكات والهريم", "badge": "موثّق",
                 "blocks": [
                     {"h3": "أهرام الملكات حول هرم منكاورع",
                      "paras": [plain_para(p, [m_menkaure]) for p in M["menkaure"][1:2]]},
                     {"h3": "أهرام الملكات والهريم في وصف الهضبة",
                      "paras": [plain_para(p, [m_giza]) for p in M["giza"][1:2]]}]})
    secs.append({"id": "sphinx", "title": "أبو الهول", "badge": "موثّق",
                 "blocks": [{"h3": "التمثال ومعبده", "paras": [plain_para(p, [m_sphinx]) for p in M["sphinx"]]}]})
    secs.append({"id": "cemeteries", "title": "الجبانتان الشرقية والغربية", "badge": "موثّق",
                 "blocks": [{"h3": "جبانتا خوفو", "paras": [plain_para(p, [m_cem]) for p in M["cemetery"]]}]})
    secs.append({"id": "workers", "title": "مدينة العمال وجبانتها", "badge": "موثّق",
                 "blocks": [{"h3": "حيط الغراب", "paras": [plain_para(p, [m_workers]) for p in M["workers"]]}]})
    secs.append({
        "id": "private-tombs", "title": "المقابر الخاصة على الهضبة", "badge": "موثّق",
        "blocks": [{"h3": "لماذا لكل مقبرة قسمها", "paras": [plain_para(intro["paras"][0]["text"], [])]}],
        "link": {"href": "/sites/01-hdbh-algyzh/tombs/", "text": "فهرس المقابر"},
    })
    order = ["g7510", "g7650-akhethetep-meretites", "g7550-duaenhor", "g7660-kaemsekhem",
             "g7760-minzedef", "g7837-ankhmare", "g7851-wermeru", "g7948-rakhefankh", "bebib"]
    for k in order:
        secs.append(tomb_section("01-hdbh-algyzh/" + k, src))
    secs.append({"id": "ptah", "title": "معبود منف: بتاح و«فتاح في جنوب جداره»", "badge": "موثّق",
                 "blocks": [{"h3": "اسم منف ومعبودها",
                             "paras": [plain_para(p["text"], [b_selim]) for p in s3["paras"] if not p["note"]],
                             "notes": [p["text"] for p in s3["paras"] if p["note"]]}]})
    secs.append({"id": "kings", "title": "من يخصّها من الملوك", "badge": "موثّق", "kind": "links",
                 "blocks": [{"h3": "ملوك الأسرة الرابعة", "paras": [plain_para(s4["paras"][0]["text"], [])]}],
                 "items": s4["links"]})
    secs.append({"id": "nearby", "title": "المواقع المجاورة", "badge": "موثّق", "kind": "links",
                 "blocks": [], "items": s5["links"]})
    secs.append({"id": "photos", "title": "صور الهرم الأكبر", "badge": "موثّق", "kind": "links",
                 "blocks": [{"h3": "ثماني عشرة صورة في المعرض", "paras": [plain_para(
                     "ثماني عشرة صورة للهرم الأكبر: منظر عام له مع الهضبة، وقاعدته وكتله، ومدخله، ووجهه الشرقي. "
                     "كل صورة في المعرض بسجلها: مؤلفها ورخصتها وصفحة ملفها في ويكيميديا كومنز.", [])]}],
                 "items": [{"href": "/gallery/?m=khwfw", "text": "معرض صور الهرم الأكبر (18 صورة)"}]})

    gaps = [
        "بعد الهرم الأكبر وعهد خوفو، لا يوجد في المصادر المفتوحة التي فتحناها وصف تفصيلي لكل أثر على الهضبة "
        "(المعابد الجنائزية، المدينة السكنية للعمال) بأرقام صفحات.",
        "كتاب زاهي حواس «بناة الأهرام» — وفيه ٢٦ موضعًا عن الجيزة — غير متاح لنا كنص مفتوح بعد، وهو أهم ما ينقص هذه الصفحة.",
        "أرقام أبعاد الهرم تحتاج مراجعة على نسخة ورقية قبل النشر، لأن مسح الكتاب المشوّف شوّه الأرقام.",
        "لا نكتب في هذه الصفحة ما لا مصدر له. ما ينقص مذكور هنا حتى يُضاف بنص منسوب إلى صاحبه.",
    ]
    about = [
        {"h3": "المحتوى", "p": "كل فقرة منسوبة إلى صاحبها: صفحات وزارة السياحة والآثار بلينكها، والكتب بأرقام صفحاتها. وما لم نجد له مصدرًا مذكور في «ما ينقص هذه الصفحة» ولا يُكتب."},
        {"h3": "الصور", "p": "صورة الغلاف توليد توضيحي بالذكاء الاصطناعي وليست صورة فوتوغرافية للموقع. وبانرات الأقسام زخرفية بلا صورة، وفيها عنوان القسم وحده، ولم نضع فيها صورة أثر لا نملك صورته."},
        {"h3": "المراجع", "p": "لم نستخدم ويكيبيديا في هذه الصفحة."},
    ]
    return build("01-hdbh-algyzh", "هضبة الجيزة", "GIZA PLATEAU",
                 "جبانة منف الملكية في عصر الأسرة الرابعة: الهرم الأكبر وهرما خفرع ومنكاورع وأبو الهول، "
                 "والجبانتان الشرقية والغربية، والمقابر الخاصة، كما تصفها وزارة السياحة والآثار والكتب المصرية.",
                 [{"k": "الاسم بالإنجليزية", "v": "GIZA PLATEAU"},
                  {"k": "الموقع", "v": "شمال منف – الضفة الغربية للنيل"},
                  {"k": "الفترة", "v": "الأسرة الرابعة – الدولة القديمة"}],
                 secs, src, gaps, about,
                 {"img": "/assets/sites/01-hdbh-algyzh.webp",
                  "srcset": "/assets/sites/01-hdbh-algyzh.720.webp 720w, /assets/sites/01-hdbh-algyzh.1000.webp 1000w",
                  "alt": "هضبة الجيزة"})


# ---------------------------------------------------------------- BENI HASAN
def beni_hasan():
    src = Sources()
    m_bh = src.add("m:bh", MIN_URL["bh"][1], "صفحة الموقع الرسمي", MIN_URL["bh"][0])
    m_khnum = src.add("m:khnumhotep", MIN_URL["khnumhotep"][1], "صفحة الأثر الرسمية", MIN_URL["khnumhotep"][0])
    m_amen = src.add("m:amenemhat", MIN_URL["amenemhat"][1], "صفحة الأثر الرسمية", MIN_URL["amenemhat"][0])
    m_khety = src.add("m:khety", MIN_URL["khety"][1], "صفحة الأثر الرسمية", MIN_URL["khety"][0])

    s1 = site_section(LEG["sites"]["07-bny-hsn"], "s1")
    s2 = site_section(LEG["sites"]["07-bny-hsn"], "s2")
    s3 = site_section(LEG["sites"]["07-bny-hsn"], "s3")
    intro = site_section(LEG["sites"]["07-bny-hsn"], "tombs")

    secs = [{
        "id": "site", "title": "الجبانة والموقع", "badge": "موثّق",
        "blocks": [
            {"h3": "الجبانتان: السفلى والعلوية",
             "paras": [plain_para(p["text"], [m_bh]) for p in s1["paras"] if not p["note"]]},
            {"h3": "ما تقوله الوزارة عن الموقع",
             "paras": [plain_para(p, [m_bh]) for p in M["bh"]]},
        ],
    }, {
        "id": "walls", "title": "جدران المقابر: حياة يومية وحروب وقدوم الأجانب", "badge": "موثّق",
        "blocks": [{"h3": "ما على الجدران",
                    "paras": [plain_para(p["text"], [m_bh]) for p in s2["paras"] if not p["note"]]}],
    }, {
        "id": "private-tombs", "title": "مقابر الجبانة العلوية", "badge": "موثّق",
        "blocks": [{"h3": "لماذا لكل مقبرة قسمها", "paras": [plain_para(intro["paras"][0]["text"], [])]}],
        "link": {"href": "/sites/07-bny-hsn/tombs/", "text": "فهرس المقابر"},
    }, {
        "id": "khnumhotep", "title": "مقبرة خنوم حتب الثاني", "kicker": "بني حسن 3", "badge": "موثّق",
        "blocks": [{"h3": "الصالة والجدران", "paras": [plain_para(p, [m_khnum]) for p in M["khnumhotep"]]}],
    }, {
        "id": "amenemhat", "title": "مقبرة أمنمحات", "kicker": "بني حسن 2", "badge": "موثّق",
        "blocks": [{"h3": "الصالة والجدران", "paras": [plain_para(p, [m_amen]) for p in M["amenemhat"]]}],
    }, {
        "id": "khety", "title": "مقبرة خيتي", "kicker": "بني حسن 17", "badge": "موثّق",
        "blocks": [{"h3": "الصالة والجدران", "paras": [plain_para(p, [m_khety]) for p in M["khety"]]}],
    }]
    count_text = ("فالمقابر المنحوتة في الصخر التي يُقصد بها «مقابر النبلاء» في الجبانة العلوية ٣٩ مقبرة، "
                  "وفيها ١٢ مقبرة جدرانها مصورة. والجبانة السفلية ليست مقابر نبلاء منحوتة، بل نحو ٨٠٠ مقبرة "
                  "على منحدرات التلال، أكثرها آبار، لموظفين من عصر الانتقال الأول إلى الدولة الوسطى. "
                  "فمن قال ٣٤ أو ٣٧ فهو يعدّ مجموعة فرعية، لا الجبانة كلها.")
    secs.append({"id": "count", "title": "كم مقبرة في بني حسن؟", "badge": "موثّق",
                 "blocks": [
                     {"h3": "العدد في صفحة الوزارة", "paras": [plain_para(p, [m_bh]) for p in M["bh"][1:2]]},
                     {"h3": "ما يعنيه العدد", "paras": [plain_para(count_text, [m_bh])]},
                 ]})
    # Khety: add the wall-by-wall record (docs/bh-17-khety.json) to the Ministry description
    rec17 = json.load(open("/tmp/pa/docs/bh-17-khety.json", encoding="utf-8"))
    khety = [x for x in secs if x["id"] == "khety"][0]
    local17 = {}
    for src17 in rec17["sources"]:
        cit = src17.get("author", "") + ("، " if src17.get("author") else "") + src17.get("title", "")
        if src17.get("year"):
            cit += "، " + str(src17["year"])
        local17[src17["n"]] = src.add("t:" + (src17.get("url") or cit), cit, src17.get("where", ""),
                                      src17.get("url", ""), src17.get("lang", "foreign"))
    for s17 in rec17["sections"]:
        paras17 = []
        for pp in s17["paras"]:
            refs17 = [int(x) for x in re.findall(r"\[(\d+)\]", pp)]
            txt17 = re.sub(r"\s*\[\d+\]", "", pp).strip()
            paras17.append(plain_para(txt17, [local17[n] for n in refs17 if n in local17]))
        khety["blocks"].append({"h3": s17["title"], "paras": paras17})
    khety["facts"] = rec17["facts"]

    bh15 = tomb_section("07-bny-hsn/bh-15", src)
    m_baqet = src.add("m:baqet", MIN_URL["baqet"][1], "صفحة الأثر الرسمية", MIN_URL["baqet"][0])
    bh15["blocks"].insert(1, {"h3": "وصف وزارة السياحة والآثار", "paras": [plain_para(p, [m_baqet]) for p in M["baqet"]]})
    secs.append(bh15)
    secs.append({"id": "kings", "title": "من يخصّها من الملوك", "badge": "موثّق", "kind": "links",
                 "blocks": [{"h3": "ملوك الدولة الوسطى", "paras": [plain_para(s3["paras"][0]["text"], [])]}],
                 "items": s3["links"]})

    gaps = [
        "لا نعرف بعدُ أسماء أصحاب المقابر الـ39 كلها بأرقامها من مصدر رسمي مفتوح، ولا أي مقبرة تحمل أي رقم.",
        "صفحة الوزارة لا تعطي أرقامًا عن أبعاد المقابر أو تواريخ حفرها، ولا تفاصيل عن مقبرة إيبي.",
        "لا نكتب في هذه الصفحة ما لا مصدر له. ما ينقص مذكور هنا حتى يُضاف بنص منسوب إلى صاحبه.",
    ]
    about = [
        {"h3": "المحتوى", "p": "كل فقرة منسوبة: صفحات وزارة السياحة والآثار بلينكها، وسجل المقبرة المنشور. وما لم نجد له مصدرًا مذكور في «ما ينقص هذه الصفحة» ولا يُكتب."},
        {"h3": "الصور", "p": "صورة الغلاف توليد توضيحي بالذكاء الاصطناعي وليست صورة فوتوغرافية للموقع. وبانرات الأقسام زخرفية بلا صورة، وفيها عنوان القسم وحده."},
        {"h3": "المراجع", "p": "لم نستخدم ويكيبيديا في هذه الصفحة."},
    ]
    return build("07-bny-hsn", "بني حسن", "BENI HASAN",
                 "جبانة حكام إقليم الوعل في المنيا: ٣٩ مقبرة منحوتة في الصخر بالجبانة العلوية، "
                 "واثنتا عشرة منها بجدران مصورة، كما تصفها وزارة السياحة والآثار وسجل المقابر.",
                 [{"k": "الاسم بالإنجليزية", "v": "BENI HASAN"},
                  {"k": "الموقع", "v": "المنيا – الضفة الشرقية للنيل"},
                  {"k": "الفترة", "v": "الأسرة الحادية عشرة والثانية عشرة"}],
                 secs, src, gaps, about,
                 {"img": "/assets/sites/07-bny-hsn.webp",
                  "srcset": "/assets/sites/07-bny-hsn.720.webp 720w, /assets/sites/07-bny-hsn.1000.webp 1000w",
                  "alt": "بني حسن"})


def words(o):
    return len(re.findall(r"[\u0600-\u06FF]+", json.dumps(o, ensure_ascii=False)))


for name, rec in (("01-hdbh-algyzh", giza()), ("07-bny-hsn", beni_hasan())):
    path = "/tmp/pa/data/sites/%s.json" % name
    json.dump(rec, open(path, "w"), ensure_ascii=False, indent=1)
    print("==", name, "| sections", len(rec["sections"]), "| sources", len(rec["sources"]), "| arabic words in JSON", words(rec))
    for s in rec["sections"]:
        w = len(re.findall(r"[\u0600-\u06FF]+", json.dumps(s, ensure_ascii=False)))
        print("   %-28s %-6s %5d words  blocks=%d" % (s["id"], s.get("badge", ""), w, len(s.get("blocks", []))))
