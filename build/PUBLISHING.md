# قواعد النشر (Per Ankh)

## هوية المؤلف في كل كوميت يوصل للموقع

كل كوميت يوصل إلى النشر لازم يكون مؤلفه:

    gamalnabeh25-sudo <gamalnabeh25@gmail.com>

فيرسل لا يقبل نشرًا يكون فيه مؤلف الكوميت الأخير حسابًا لا يملك صلاحية على المشروع، ويرفض النشر بصمت من جهة الموقع.

- 26 نوفمبر 2026: كوميت باسم "instinct" أوقف النشر.
- 11 ديسمبر 2026: نفس الشيء باسم "Per Ankh <build@per-ankh.local>"، وصل مع cherry-pick من فرع البناء.

الـ cherry-pick يحمل مؤلف الفرع الأصلي. لذلك تُسحق نافذة النشر في كوميت واحد ثم يُعاد تأليفه بالحساب الصحيح:

    git reset --soft origin/main
    git config user.name "gamalnabeh25-sudo"
    git config user.email "gamalnabeh25@gmail.com"
    git commit -m "Publish window <date>: <what shipped>"

## نافذة واحدة = كوميت واحد = نشر واحد

قبل دمج أي فرع، اقرأ عدد الكوميتات التي يضيفها لا اسمه:

    git rev-list --count origin/main..origin/<branch>

فرع مبني على `content/kings-data` ليس فرع إصلاح صغيرًا، هو كل ما بعد main. في 11 ديسمبر كان فرع "إصلاح خانات خوفو" 63 كوميتًا لا 2، ودمجه كان سينشر شغلًا محفوظًا لم يراجعه أحد. الصحيح: cherry-pick للكوميتات المطلوبة فقط.

## نوافذ النشر

- 00:00 و 12:00 بتوقيت القاهرة.
- مراجعة ما سيُنشر قبل كل نافذة: 23:30 و 11:30.
- لا يُنشر شيء في انتظار موافقة؛ الفحص الفاشل وحده يوقف الدفعة.

## فحوص ما قبل النشر

    python3 build/check_pages.py          # بنية الصفحات: خانات الإحصاءات المفتوحة وغيرها، ومعه حارس الكلمات المحظورة
    python3 build/check_words.py          # فرعون وفراعنة بأي صيغة، وإله/آلهة خارج اقتباس أو عنوان مصدر
    python3 <gate>/check.py <tree>        # canonical، sitemap، الأصول المفقودة، مراسي المراجع، أزرار الاستماع

قواعد ثابتة:
- لا تظهر أيقونة استماع لقسم ليس له mp3.
- لا تُنشر صورة بلا مصدرها في بلوك المصادر، ولا صورة لا تُطابق الموضوع المكتوب على البطاقة.
- كل صفحة indexable لها canonical، وكل صفحة في sitemap لها صفحة.

## الحرس الذي لا يمكن أن يفشل

درس من حرّاس اليوم، ويُقاس على كل حرس نضيفه:

- حرس لا يعمل إلا بعلَم اختياري هو حرس لا يعمل. الهوك والبناء في Vercel يناديان الملف بلا وسائط، فالعلَم الذي يُنسى هو الحرس الذي يُنسى. لذلك حرس الخطوط يعمل افتراضيًا و`--no-fonts` هو الاستثناء.
- وفرع في `main()` يعود قبل أن يصل إلى الفحص الثاني يعني أن الفحصين لا يمكن أن يفشلا في تشغيل واحد: أحدهما يُبتلع. الآن كل فحص يطبع نتيجته وأي فشل يضبط كود الخروج.
- الفحص الذي يُثبت وجود الملف ليس فحصًا. الخط الذي خسر U+2039 وU+2212 كان موجودًا وسليمًا و66 كيلوبايت، وكل فحص وجود كان سيمرّره. الفحص الصحيح هو تغطية: كل حرف في نص الصفحات إمّا في جدول محارف الخط أو في قائمة استثناءات مكتوبة في الحرس نفسه.
- حرس الخطوط يقرأ ملفات `assets/fonts/`، فينزل معها لا قبلها. حرس يفشل في شجرة بلا ملفات خطوط يتحول، مع `ignoreCommand`، إلى بناء ملغى يظهر في GitHub كنجاح.

القاعدة: قبل أن نثق بحرس نكسره على نسخة من الشجرة ونرى الرسالة وكود خروج غير صفري. حرس لم يُكسر مرة ليس حرسًا مُثبتًا.

## الحارس يقرأ الملفات، والصفحة تُفحص بالمتصفح

النصّ الذي يُنشأ وقت التشغيل لا يراه فحص يقرأ الملفات. عشر صفحات في `/community/` تحمل العلامة 𓂀 في الهيدر، ولا واحدة منها تُعطي ذلك الامتداد خطًّا في تنسيقها: كان يأخذ خطّ المتصفح الافتراضي (Times New Roman) ويُرسم مربعًا، وحارس الخطوط كان أخضر. الأخضر كان صحيحًا عن الملفات وكاذبًا عن الصفحة، وهذا أسوأ من غياب الحارس، لأن الأخضر يُقرأ شهادة.

القاعدة العامة: قبل أن تُصدّق «صفر»، اسأل: هل هذه الأداة تنظر إلى هذا؟ إن لم تكن تنظر، فالصفر ليس نتيجة، بل غياب سؤال.

وما يُفحص بالمتصفح الآن، ويُعاد عند أي تغيير في الهيدر أو في `assets/fonts.css`: يُقاس عرض 𓂀 مقابل عرض .notdef عند 40px في صفحة محمّلة فعلًا، والحكم أن الأوسع يعني أن العائلة وصلت. القائمة:

    /community/  /community/article/  /community/articles/  /community/discussion/
    /community/discussions/  /community/leaderboard/  /community/me/
    /community/member/  /community/new-discussion/  /community/write/

آخر قياس: 50 مقابل 26 في العشر جميعًا. هذا فحص يدوي لا يعمل في CI، ويُكتب هكذا لا أكثر: النصّ الذي يُنشأ وقت التشغيل غير مُفحوص تلقائيًا، ومن يدّعي غير ذلك يقيس الملفات ويسمّيه صفحة.

## A generator that emits less than the page it replaces is a deletion

A re-render is a comparison of two rendered pages, never of data against data.
The lost markup is generated, not written, so `git diff` shows a small, tidy
change and says nothing about the banners, figures or tables that went.

Two rules follow, and both are enforced by `build/check_rebuild.py`:

1. Rebuild a section by replacing only its prose. Take the section markup the
   page already has, swap its paragraph elements for the paragraphs in the data
   file, and leave every other element where it is. You are not deciding what to
   keep; you are deciding what to replace, and the only thing you replace is
   prose. If a section's paragraphs do not line up one for one with the data,
   the section is not rebuilt and the build stops with the section's name.
2. Before any regenerated page is pushed, count on the old page and on the new
   one: banner images, `<details>` sections, `<img>` elements and the length of
   the visible text. Banners, sections and images must come out equal. A drop in
   any of them stops the push and names the page and the count.

Run it as the last step before a push:

    python3 build/render_king.py <slug>
    python3 build/check_rebuild.py          # every page changed against HEAD
    python3 build/check_rebuild.py <slug>   # one page

A section left exactly as it was is a safe outcome. A section that lost a table
is not.

## الإسناد: ادّعاء هوية، لا تشابه أسماء
قبل ربط نقطة بسجل منشور، لازم يكون فيه ادّعاء هوية في البيانات (مثل P1584 في Wikidata
الذي يقول «هذا العنصر هو سجل بلياديس رقم كذا») أو تطابق مسافة موثّق، لا تشابه اسم.
اسم قريب ليس مكانًا واحدًا: الجبلين وPathyris على 12.6 كم، وتل بسطة وBoubastos على 150 كم.
الرقم الذي يبرّر القاعدة: مطابقة الأسماء أعطت 1 من 44؛ ادّعاء الهوية أعطى 35 من 322.

## ترتيب الرقع
رقعة بتتبني على أساس قديم بتفشل بعد ما يكون الشغل خلص. اسحب `origin/main` قبل كل رقعة، من غير استثناء.
ولو رقعتين بتلمس نفس السطور، الترتيب مش تفصيلة: اللي بتضيف تسبق اللي بتشيل.

## المرجع هو ls-remote، مش origin/main المحلي
`git fetch` لوحده مش بيحرّك مرجع `origin/main`. قبل أي رقعة: `git fetch` ثم `git ls-remote origin main`،
وابنِ على الـhash اللي رجع من `ls-remote`، مش على `origin/main` المحلي. المحلي ممكن يكون ورا وانت مش حاسس.
ولو `git apply --check` فشل، ده أول حاجة تتأكد منها.

## دين تقني معروف: ٣٦ صفحة ملك مش على قالب الـrenderer
`build/render_king.py` بيبني الصفحات اللي فيها `<article class="pa-article">`. المقيس اليوم: ١٥٥ صفحة ملك،
**٣٦ منهم بلا `pa-article`**، فالـrenderer بيرفضهم ("no article block found")، وأي إصلاح فيهم بيتعمل مرتين:
مرة في `data/kings/<slug>.json` ومرة في الـhtml. الـ٣٦:
019-khwfw، 088، 107، 108، 109، 110، 112، 114، 115، 116، 121، 122، 123، 124، 125، 126، 127، 129، 130،
131، 132، 133، 134، 135، 136، 139، 141، 142، 146، 147، 148، 156، 157، 158، 159، 160.
التحويل شغل جولة كاملة: تنقل المحتوى للبيانات، تولّد، وتقارن الناتج بالصفحة الحيّة نصًّا نصًّا.

## Known state: reference lists without a copy link

Measured on the whole site on 13 December 2026: **174 of 356 reference-list
entries carry no `<a href>` at all**. They name a book or an article and give no
way to reach the copy that was read. The count is on the raw markup, one entry
per `<li id="rN">`, so it does not depend on how the text is parsed.

This is a known, measured state, not an accepted one. A citation is finished
when it names the edition it was read from and links that exact copy; an entry
without a link is unfinished. Re-measure before quoting the number:

    python3 - <<'PY'
    import re, glob
    tot = nolink = 0
    for f in glob.glob('**/index.html', recursive=True):
        s = open(f, encoding='utf-8').read()
        i = s.find('<ol class="rl">'); j = s.find('</ol>', i)
        if i < 0: continue
        for m in re.finditer(r'<li id="r\d+">(.*?)</li>', s[i:j], re.S):
            tot += 1
            if '<a href' not in m.group(1): nolink += 1
    print(nolink, 'of', tot)
    PY

Measure on raw markup, never on text with the links stripped out: a stripped
`<a>` leaves a trailing colon behind, which reads like a broken entry and is not.

## إزاحة الصفحات: لا إزاحة واحدة للكتاب
نور الدين، آثار وحضارة مصر القديمة ج1: الإزاحة −٢ في أول الكتاب، و−٤ في قسم اللغة وقسم الأهرام.
رقم الصفحة بيتقرا من صفحته على الصورة، مش بيتحوّل بطرح ثابت. أي كتاب مسكان جديد يبدأ بقياس إزاحته في موضعين على الأقل.

## مسكان صالح: ترتيب الصفحات مش ترتيب الكتاب
نسخة صالح المسكانة صفحاتها مش بترتيب الكتاب، فمالهاش إزاحة. حساب الإزاحة على تلات صفحات طلّع تلات نتايج مختلفة.
أي «نضيف ١٦» هيطلع رقم غلط واثق من نفسه، والواثق بيخدع أكتر من الناقص. الرقم بيتقرا من صفحته.

## رقم واحد على دعويين في مكانين = الرقم مش مقروء
«146» اتحط على دعويين مكانهم في الكتاب مختلف (132 و66). الرقم ما اتقراش من صفحة أصلًا.
الأرقام المولّدة من سياق بتبان زي المقروءة، والفرق ما بيبانش غير لما تفتح الصفحة.

## A guard that blocks correct text is a defect in the guard

A Latin-1 character (Stünkel's ü, U+00FC) failed check_pages because the font
subsets we ship were built without it. The name was correct; the guard was
wrong. The text is not edited to please a guard: the range U+00A0–U+00FF is
allowed as a system-font fallback and counted in the report, and the name stays
as its owner writes it.

When a check fails on a character, ask in this order: does the browser draw it
(open the page and look), is our subset the thing that is short, and only then
whether the text is wrong. Rewriting a scholar's name is the last resort, never
the first.

## Rules learned the hard way

**The text layer locates the words; the number is read from the image.** The OCR layer said
«١٤ كم» where the page prints ٤٥ كم, and «١٩٨١» where it prints ١٨٩٣. The error is in the
digit, so it passes every text check and only the image catches it. No exceptions.

**A guard that is right can still be explained wrong.** The reference scan said twenty list
entries are cited by no text, and that was true; the reading that followed, that six of them
held two sources merged into one entry, came from a truncated 120-character window that ran
past `</li>` into the next entry. Every one of the twenty is a single clean source. A
convincing number with a wrong explanation is as dangerous as a wrong number.

**An overflow check must read body.scrollWidth as well as documentElement.scrollWidth, and
must not hide the scrollbar.** documentElement read 375 on nine /eras/ pages that were
scrolling sideways by 11px, and a browser started with --hide-scrollbars reported zero
overflow on all 287 pages. Prove any such checker with a 2000px element before trusting it.

**Disable the browser cache when measuring a stylesheet change.** The first reading after
appending rules to /assets/fonts.css said nothing had applied; the rules were live and the
profile was serving a cached copy.

**A file you edit is not always the file the page reads**, and a gate line in publish.sh is
not a gate until its script is committed: check_header_blocks sat in publish.sh for two
commits while the script itself was never added, so a fresh clone could not run the build.

## جملة نسبة المصدر ليست زيادة

**أي كوميت بيشيل أو بيعيد كتابة جملة فيها نسبة مصدر، أو إشارة إلى نسخة كتاب، يتوقف للمراجعة.**
وإذا كان شكلها «زيادة» أو «كلام عن الصفحة»، فهي ليست زيادة: هي الجملة التي تجعل الصفحة موثّقة.

- 13 ديسمبر 2026 (`101199d8`): كوميت تنضيف استبدل جملة صندوق «تنبيه» — «لا نضيف تفاصيل لم تثبت في مصدر فتحناه وقرأنا نصه، وحيث يختلف المصدران ننسب كل رأي لصاحبه» — بجملة قصيرة، وكان القرار المسجّل قبلها بيوم أن النص صحيح ولا يتغيّر. أُعيدت في `c598cf20` على ٥٣ صفحة.
- ونفس الشيء في ٤٠ صفحة: ١٥١ جملة أُعيدت كتابتها و١٩ جملة شُالت، منها سطور مراجع بروابط، وواحدة بدّلت الشاهد نفسه («نشرة فاكتوم آرته» ← «هورنونج»). حُجزت الدفعة عنها.
- **سطر المرجع ليس جملة: شيل سطر مرجع = شيل مصدر.**

البوابة التي تمنع تكرار ذلك: `build/check_content_diff.py` — تقارن النص الظاهر لكل صفحة اتغيّرت مع `origin/main` كلمة بكلمة، وتفشل على أي كلمة ضاعت. الموافقات في `build/known_content_diff.txt`، كل سطر بسببه.

> **بند مؤجّل (٢٠ ديسمبر ٢٠٢٦):** `check_content_diff` بقى له سجل مزدوج مع بوابة الجمل `build/check_text_loss.py` — نفس الشيل بيتسجل مرتين، مرة توكنز ومرة جمل. التكرار مقصود ومؤقتًا مقبول (بوابة زيادة أهون من بوابة ناقصة)، ويتشاور الاتنين بعد نافذتين، مش الليلة. السطور المزدوجة معلّمة في `known_content_diff.txt` بتاريخ ٢٠٢٦-١٢-٢٠.

> **`still on the page` مش رقم دايمًا ٢٨:** السجل ٢٨ سطرًا، واللي بيتغيّر هو نصيب كل سطر منهم — على `a0e058d3` لوحده: **٠ معروف · ٢٨ لسه على الصفحة**؛ وبعد رقعة المراجع بس: **١٣ معروف · ١٥ لسه**؛ وعلى شجرة نافذة ٢٢/١٢ كاملة: **٢٨ معروف · ٠ لسه**. الرقم ٢٨ ثابت لأنه عدد السطور، والفرق بين الحالات هو الفرق بين «الجملة لسه في الصفحة» و«الرقعة شالتها» — والبوابة مستقلة عن ترتيب الرقع، وده اللي بيبان من التلاتة.

## الرقع الجاية من وكلاء تانيين

**الوكيل اللي بيبني في مجلده يبعت الملفات اللي غيّرها بس — `git diff`، مش `cp -r` للمجلد اللي بيشتغل فيه.**

- 14 ديسمبر 2026: رقع من وكيل الأسئلة كانت بتاخد `assets/` كامل مع كل بناء، فدخل فيها `amiri-700.woff2` و`coverage.txt` و`fonts.css` و`page-community.css` و`quiz.css` و`quiz.js`. تطبيقها كان بيرجّع `main` لنسخة الأصول القديمة ويمسح إصلاح الخط وإصلاح `page-community.css` في نفس الوقت.
- **القاعدة: أول حاجة `git diff --stat` على أي رقعة. أي مسار تحت `assets/` = رفض بلا مناقشة.** `assets/` ملك `main`، ومفيش وكيل بيبعت نسخة منه.
- الرقعة المقبولة من وكيل الأسئلة هي `01ca9af7` وحدها (ستة ملفات: `bank.json` · `index.html` · `008-qa-aa.json` · ٣ سكربتات).

## الحارس اللي بيسكت

**البوابة اللي بتتخطّى حاجة لأنها مش فاهماها بتقول «تمام» على حاجة عمرها ما قاستها، والسكوت أخطر من الرقم الغلط لأن محدش بيسأل عنه.**

في ١٤ ديسمبر ٢٠٢٦ اتصلحت تسعة أعطال، وكلهم من نفس النوع:
- بوابة تباين كانت بتقيس ٨١ عنصر على الرئيسية وتقول «صفر» — الأقسام المخفية (٣٬٩٠٨ عنصر) ما كانتش بتتفتح أصلًا. كارت الخريطة كان ١٫٠٨:١.
- بوابة يتامى كانت بتقرا HTML السيرفر: ٩٥ رابط مقابل ١٣٩ في الـDOM.
- بوابة وصول كانت بتتخطّى أي رابط مش بادئ بـ`/`، فـ`href="interior/"` ما كانش بيتّبع.
- `check_content_diff` ما كانش بيفرّق بين «كلمة ضاعت» و«صفحة اتحذفت».
- `sitemap.xml` اتعاد توليده وطلع ناقص رابطين شغالين على الحيّ.

**القاعدة: قبل ما تصدّق بوابة، اسألها «كام حاجة ما قستهاش؟» — واطبع الرقم.** كل بوابة هنا بتطبع عدد اللي قاسته وعدد اللي فاتها، واللي بيفشل على قصد بيتأكد في الاتجاهين: حال بيفشل وحال بينجح.

## اتجاه واحد مش قياس

**`git log origin/main..main` بيقيس «أنا قدّام بكام» وبس. لازم معاه `git log main..origin/main` — «أنا ورا بكام».**

في ١٤ ديسمبر ٢٠٢٦ قِست الاتجاه الأول: طلع ٣٩، وقريتها «٣٩ كوميت لقدام»، وبنيت عليها ست ساعات شغل ودفعة كاملة. الحقيقة كانت **٣٩ لقدام و٢٧ لورا**: الفرع اتفرّع من `4f73e920` قبل ٢٧ كوميت وصلوا `main`، و٢٦٢ ملف كانت في شجرتي على نسخة نقطة التفرّع — يعني الدفع كان هيمسح شغلًا حيّ (سطور مراجع ٣٥ صفحة ملك، وانحرافات هنداوي في ٤٠ ملف، وأربع صفحات معتقدات).

**الصح، في سطر واحد قبل أي دفعة:**

    git rev-list --count origin/main..HEAD; git rev-list --count HEAD..origin/main

**لو التاني مش صفر، مفيش دفع — فيه فرع متفرّع، والدفعة مش جاهزة مهما كانت البوابات خضرا.**

## الدمج يُحكم على الصفحة المرسومة، مش على الفرق

في ١٧ ديسمبر ٢٠٢٦ دمجت صفحة ملك وحلّيت التعارض سطرًا بسطر. الكوميت عدّى، والملف اتفتح، والحجم اتغير من 189KB لـ95KB، وقُلت «اتصلح». الصفحة كان فيها **نسختين كاملتين من المقال**: عنوانان `<h1>`، مقالان `<article>`، ثمانية أقسام بدل أربعة، وسبع أزرار صوت بدل أربعة — نسخة أزرارها «قريبًا» ونسخة أزرارها شغالة، متداخلتين. الحجم مش دليل: النسختين مع بعض أكبر، لكن مفيش رقم في الحجم بيقول «مكرر».

**القاعدة**: الصفحة مولّدة من `data/kings/<slug>.json`، فالحكم إن **كل فقرة في الداتا تظهر في الصفحة مرة واحدة**. قبل ما تقول «الدمج صح»:

    # من الـDOM المرسوم، مش من الملف
    h1 = 1 · article = 1 · عدد الأقسام = عدد الأقسام في الداتا · كل فقرة مرة واحدة (0 ناقصة، 0 مكررة)

وخد بالك: «النسخة اللي شغالة» مش دليل إنها الصح. النسخة الملخبطة كانت بتشتغل برضه. اللي يفصل هو الداتا: أي نسخة صفحتها مطابقة للداتا هي الصح، والتانية بتتشال كاملة بدل ما تتصلّح بإيد.

## لقطة fullPage بتحكم على صور لسه ما اترسمتش

في نفس اليوم بعتت لقطة fullPage فيها ثلاث خانات بانر فاضية، وبنيت عليها شكّ في الصفحة. الصفحة كانت سليمة: الصور `loading="lazy"` تحت الشاشة، واللقطة بتاخد الصفحة كلها مرة واحدة قبل ما الصور ترسم، فطلعت الإطارات بس. ونفس اللقطة طلّعت شريط أصفر ومستطيل أبيض حوالين نص عادي (سطر وصف الصفحة) لأن اللزق بيمزج الغلاف مع اللي تحته.

**القاعدة**: أي تحقق بصري من الـviewport (سكرول للمكان وقرار)، أو بعد `networkidle2` + تمرير على الصفحة كلها + انتظار الصور (`img.complete && naturalWidth>0`). لقطة fullPage تصلح للنظرة العامة بس، ومش دليل على «خانة فاضية».

**واللي بيتقاس مكان الشك**: عدد الصفحات اللي فيها `<img class="bnr">` وملفها مش موجود = 0 من 120 صفحة. الرقم ده هو اللي يتحكم في الشك، مش اللقطة.
