# Source audit — 038, 040, 042, 043, 052, 055, 056

Recorded 2026-12-11 while staging these files for the window after the 2026-12-12 00:00 publish.
Written down so the next person knows which link carries the argument and which is only corroboration,
and so a 403 from a bot filter is not mistaken later for a dead link.

## Independence

Each page stands on sources by distinct authors and distinct works. No author is counted twice,
no second edition of a work already counted, no single source cited twice to reach the count.

| king | sources | count |
|---|---|---|
| 038 إنتف الأول | سليم حسن ج3 · عبد الحليم نور الدين ج1 · UCL Digital Egypt · Livius · Britannica (list of pharaohs) | 5 |
| 040 إنتف الثالث | سليم حسن ج3 · عبد الحليم نور الدين ج1 · UCL Digital Egypt · Livius · Britannica (list of pharaohs) | 5 |
| 042 منتوحتب الثالث | سليم حسن ج3 · عبد العزيز صالح ج1 · UCL Digital Egypt · Livius | 4 |
| 043 منتوحتب الرابع | سليم حسن ج3 · عبد العزيز صالح ج1 · UCL Digital Egypt · Livius | 4 |
| 052 سوبك حتب الرابع | سليم حسن ج4 only — approved exception, status `single-source-declared`, declared on the page itself | 1 |
| 055 أحمس الأول | سليم حسن ج4 · UCL Digital Egypt · Britannica | 3 |
| 056 أمنحتب الأول | سليم حسن ج4 · UCL Digital Egypt · Britannica · NMEC (وزارة السياحة والآثار) | 4 |

## Which link is load-bearing

- **سليم حسن** carries the substance on every one of these pages: the narrative, the page-level
  citations, and in 052 the whole page. If one link had to survive, it is this one.
- **UCL Digital Egypt** carries the specific facts that the Arabic sources do not state
  (titulary, object numbers such as UC 15516, the bibliography entries). Load-bearing where quoted.
- **Livius** carries the dynasty order and the dates of the period. It is also the source that
  disagrees with the site's numbering in 038 («تبيا منتوحتب الأول»), which is printed as a disagreement.
- **Britannica** is the weakest of the four. On 038 and 040 it is a list-of-pharaohs page, not a
  passage, and it is used for a single chronological claim. On 055 its accession figure was
  deliberately not turned into a range because the page gives no end date. Treat it as corroboration,
  not as the basis of any statement.
- **NMEC** (056 only) is the ministry page for the royal mummies hall; it is used for parentage.

## Link reachability, 2026-12-11

| host | scripted request | note |
|---|---|---|
| archive.org | 200 | readable by a script |
| nmec.gov.eg | 200 | readable by a script |
| ucl.ac.uk (Digital Egypt) | 403 + Cloudflare challenge | alive for a reader, not readable by a script |
| livius.org | 403 + challenge with a browser user agent, 200 without | alive; not reliably script-readable |
| kids.britannica.com | 403 + Cloudflare challenge | alive for a reader, not readable by a script |

A 403 here is a bot filter, not a dead link. Do not retire a citation on the strength of a scripted 403
alone; open it in a browser first.
