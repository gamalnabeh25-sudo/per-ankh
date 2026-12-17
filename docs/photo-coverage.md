# Photo coverage: the ceiling and the evidence

Last measured 17 Dec 2026 on branch `content/site-banners`. 17 site pages plus the index page,
which carries no banners.
Counter: `python3 build/check_site_banners.py`

| measure | count |
|---|---|
| site pages | 17 (+1 index page with no slots) |
| image slots | 77 |
| photographed | 62 |
| designed cards | 42 |
| no banner | 20 |
| empty slots | 15 |

## Per page

| page | title | photos/slots | cards | no banner |
|---|---|---|---|---|
| 01-hdbh-algyzh | هضبة الجيزة | 11/19 | 3 | 3 |
| 02-sqarh | سقارة | 3/4 | 2 | 2 |
| 03-dhshwr | دهشور | 3/3 | 2 | 1 |
| 04-abw-syr | أبو صير | 3/3 | 2 | 1 |
| 05-mydwm | ميدوم | 2/2 | 2 | 1 |
| 06-abydws | أبيدوس | 3/3 | 2 | 2 |
| 07-bny-hsn | بني حسن | 7/7 | 3 | 1 |
| 08-tybh-alaqsr | طيبة – الأقصر | 3/3 | 3 | 2 |
| 09-alkrnk | الكرنك | 7/7 | 3 | 1 |
| 10-aldyr-albhry | الدير البحري | 2/2 | 4 | 1 |
| 11-wady-almlwk | وادي الملوك | 3/3 | 3 | 1 |
| 12-tl-alamarnh | تل العمارنة | 3/3 | 2 | 1 |
| 13-abw-smbl | أبو سمبل | 3/3 | 3 | 1 |
| 14-mdynh-habw | مدينة هابو | 3/3 | 2 | 1 |
| 15-tanys | تانيس | 2/3 | 2 | 1 |
| 16-fylh | فيلة | 4/4 | 2 | 0 |
| 17-tl-qwsna | تل قويسنا | 0/5 | 2 | 0 |
| index |  | 0/0 | 0 | 0 |

## The 15 empty slots

**15 image slots have no documented free-licensed photograph.** They were searched in the
Met Collection API (v1.1), Wikimedia Commons (search by name, by tomb number, and full category
listings) and Openverse. Every rejection with its reason is in `data/sites/photos-<site>.json`
under `rejected[]`.

| page | section | section title |
|---|---|---|
| 01-hdbh-algyzh | workers | مدينة العمال وجبانتها |
| 01-hdbh-algyzh | tomb-g7510 | مقبرة عنخ حاف |
| 01-hdbh-algyzh | tomb-g7550-duaenhor | مقبرة دوا-ن-حور |
| 01-hdbh-algyzh | tomb-g7660-kaemsekhem | مقبرة كا-إم-سخم |
| 01-hdbh-algyzh | tomb-g7837-ankhmare | مقبرة عنخ ماع رع |
| 01-hdbh-algyzh | tomb-g7851-wermeru | مقبرة ورمرو |
| 01-hdbh-algyzh | tomb-g7948-rakhefankh | مقبرة رع-خع-اف-عنخ |
| 01-hdbh-algyzh | tomb-bebib | مقبرة ببيب |
| 02-sqarh | s1 | هرم سخم خت «الدفين»: المرحلة الثالثة في تطور المقبرة الملكية |
| 15-tanys | s2 | المقابر الملكية وكشف 2025 |
| 17-tl-qwsna | s1 | الموقع وأول كشف |
| 17-tl-qwsna | s2 | حفائر التسعينيات: ضريح من العصر المتأخر إلى البطلمي |
| 17-tl-qwsna | s3 | مقبرة رومانية وجبانة صقور مقدسة |
| 17-tl-qwsna | s4 | كشف 2026: وحدة جنائزية و560 أوشابتي |
| 17-tl-qwsna | s5 | لماذا يهم الموقع |

## Why these are cards and not photographs

A photograph of a different monument is a wrong fact, and an upscaled thumbnail is worse than a
designed card (rule 6). The three ways out are a Gamal decision, not a build decision:

1. keep the designed cards (the current state);
2. accept photographs under 1000 px wide and upscale them: Sekhemkhet 600x400, the Tanis tomb group
   800x530, Duaenhor 553x394, Kaemsekhem 652x569;
3. a non-free source: Gamal's own photographs, a paid stock licence, or a museum image request.
