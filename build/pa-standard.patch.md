# باتش مقترح لـ pa-standard.css — مش مطبّق، ومش هيتطبّق مني

الملف ده ملك وكيل النظام. القياسات تحت من مقارنة صفحة الجيزة بصفحة نارمر على ١٤٤٠.

## ١) `--font`: ناقص `PAName`

الحالي في `pa-standard.css`:
```
--font:"Noto Naskh Arabic",PAHiero,"Per Ankh Translit","Segoe UI",Tahoma,Arial,sans-serif
```
عند نارمر:
```
--font:"Noto Naskh Arabic",PAHiero,"Per Ankh Translit",PAName,"Segoe UI",Tahoma,Arial,sans-serif
```
`PAName` موجود في `assets/account.css` بس. الخط المقاس واحد في الصفحتين (١٧px / سطر ٢٩.٧٥px)، فالفارق في العائلة بس.

## ٢) `.body` مفيش له قاعدة خالص في `pa-standard.css`

`grep -c '\.body{'` على الملف = **٠**. نارمر بيعرّفه جوّه الصفحة، والقيمة الفعّالة على ١٤٤٠:
```
.body{padding:10px 24px 22px}
```
ونارمر عنده كمان نسختين أصغر:
```
.body{padding:6px 16px 16px}
.body{padding:4px 12px 14px}
```

**الأثر المقاس على ١٤٤٠:** الكارت ٧٢٠px في الصفحتين، والـ`pa-sec-body` ٧١٨px في الصفحتين. عرض الفقرة: **٦٣٨px عند نارمر، ٦٥٤px عندي** — الفرق ١٦px، سببه إن `.body` عندي بلا حشو.

## ٣) مش جزء من الباتش — بس لازم يتقال
`pa-standard.css` مفيهوش أي قاعدة لـ`pa-credits` ولا `refs`. يعني مكوّن «مصادر الصور» الرسمي (الجدول اللي في نارمر) موجود في الماركب بس، وتنسيقه جوّه صفحة نارمر. لحد ما ينقل للملف المشترك، أي صفحة تستخدمه هتطلع بلا تنسيق.
