# Case study: Branch sales vs target on 1,115 real stores

**Live dashboard.** https://moamen-altanahy.github.io/branch-sales-vs-target/ ·
**Code.** https://github.com/moamen-altanahy/branch-sales-vs-target

Numbers below come from `status.json` (CI run 50415373409, 19 December 2026) and from the pipeline output in
`data/cube.json`.

## The problem

A monthly sales review usually compares a branch against a target that nobody can explain. When the target is
a number in a spreadsheet, the meeting argues about the target instead of the sales. And when the dataset only
has actuals — as this one does — a dashboard that shows a "target" without saying where it came from is worse
than no dashboard.

## What was built

A review over 1,115 real German drugstores: 1,017,209 daily sales records from Rossmann, January 2013 to July
2015, EUR 5,873,180,623 in total, reduced to a cube of 1,115 stores × 31 months. The target is a rule the
reader controls — same month last year × (1 + growth%), with a per-branch override — and the page states in
Arabic and English that the dataset has no targets. Views: a monthly review with attainment bands, a branch
table with actual, target, variance and status, a trend from January 2014, and average sales per open day with
and without a promotion.

## How it is put together

`pipeline.py` builds the cube; the dashboard is a static page under `docs/` on GitHub Pages; a FastAPI app
serves the same cube over HTTP and stores target overrides and audit rows in Postgres when `DATABASE_URL` is
set. Detail in `docs/ARCHITECTURE.md`; the reasoning in `docs/DECISIONS.md`.

## The hard parts, and what was done about them

**A dataset with no targets.** The honest options were to invent a target column or to make the rule visible.
The rule won: growth is a slider, the override is explicit, and a month with no previous-year base has no
target instead of a zero.

**An aggregation that has to reconcile.** The cube is the only thing the page reads, so a silent double count
would be invisible. A test asserts the cube total equals the raw file total to the euro, that open days never
exceed the days in the month, and recomputes three stores' June 2014 sales straight from the CSV.

**Overrides that are decisions, not data.** A manual target is written as a row with an author and a request
id, so the review can say who changed it. Editing the cube would have been easier and would have destroyed the
distinction between a measurement and a judgement.

**A status file that caught a bad run.** The committed `status.json` records 200 requests and 200 errors in the
same load run, so its 27 ms p95 is not a performance claim. The generated-file rule did its job here: it made a
broken run visible instead of letting a hand-typed number cover it.

## Numbers, measured

| Measure | Number | Where it came from |
| --- | --- | --- |
| Tests | 33 (25 unit, 8 end-to-end), 0 failed | `status.json`, run 50415373409 |
| Coverage | 73.1% statements, branches, functions and lines | the coverage summary of that run |
| Load run | 200 requests, 200 errors, p95 27 ms | the same file; the error count is the finding, not the p95 |
| Data loaded | 1,115 stores × 31 months; EUR 5,873,180,623 total | `data/cube.json` and the README |
| Example month | June 2015 at 5% growth: EUR 207.4M actual vs EUR 199.5M rule target, 103.9%, 873 of 1,114 hit | the README, computed from the cube |

## What is deliberately not there

No forecast model and no attribution: the review compares actuals with a rule, and the promotions view is a
correlation the page labels as one. No dataset table in Postgres, so no restore drill. No staging deployment
with its own database.

---

# دراسة حالة: مبيعات الفروع مقابل المستهدف على 1,115 فرع حقيقي

**الداشبورد الشغال.** https://moamen-altanahy.github.io/branch-sales-vs-target/ ·
**الكود.** https://github.com/moamen-altanahy/branch-sales-vs-target

الأرقام تحت من `status.json` (تشغيل 50415373409، 19 ديسمبر 2026) ومن مخرجات الـpipeline في `data/cube.json`.

## المشكلة

مراجعة مبيعات شهرية عادةً بتقارن الفرع بمستهدف محدش عارف منين جه. ولما المستهدف رقم في شيت، الاجتماع بيتخانق
على المستهدف بدل المبيعات. ولما الداتا فيها الفعلي بس — زي الحالة هنا — داشبورد بيعرض "مستهدف" من غير ما
يقول جاي منين أسوأ من مفيش داشبورد.

## إيه اللي اتبنى

مراجعة على 1,115 صيدلية ألمانية حقيقية: 1,017,209 سطر مبيعات يومية من Rossmann، من يناير 2013 لِيوليو 2015،
بإجمالي EUR 5,873,180,623، اتقلّصت لمكعب 1,115 فرع × 31 شهر. والمستهدف قاعدة المستخدم بيتحكم فيها — مبيعات
نفس الشهر السنة اللي فاتت × (1 + النمو)، مع تعديل يدوي لأي فرع — والصفحة بتقول بالعربي والإنجليزي إن الداتا
مفيهاش مستهدفات. الشاشات: مراجعة شهرية بشرائح تحقيق، وجدول فروع بالفعلي والمستهدف والفرق والحالة، واتجاه من
يناير 2014، ومتوسط مبيعات يوم مفتوح بوجود عرض وبدونه.

## إزاي مبني

`pipeline.py` بيبني المكعب؛ والداشبورد صفحة ثابتة في `docs/` على GitHub Pages؛ وتطبيق FastAPI بيقدم نفس
المكعب على HTTP وبيخزن تعديلات المستهدف وسطور التدقيق في Postgres لو `DATABASE_URL` متظبط. التفاصيل في
`docs/ARCHITECTURE.md` والقرارات في `docs/DECISIONS.md`.

## أصعب الحاجات، وإيه اللي اتعمل فيها

**داتا مفيهاش مستهدفات.** الخيارين الأمينين: نخترع عمود مستهدف، أو نخلي القاعدة ظاهرة. القاعدة كسبت: النمو
سلايدر، والتعديل اليدوي واضح، والشهر اللي ملهوش أساس من السنة اللي فاتت مبقى ليه مستهدف بدل صفر.

**تجميع لازم يتطابق.** المكعب هو الحاجة الوحيدة اللي الصفحة بتقراها، فأي عد مزدوج في الهدوء هيبقى مخفي.
اختبار بيتأكد إن إجمالي المكعب يساوي إجمالي الملف الخام لليورو، وإن أيام الفتح مش بتعدي أيام الشهر، وبيعيد
حساب مبيعات تلات فروع في يونيو 2014 من الـCSV.

**التعديلات قرارات مش بيانات.** المستهدف اليدوي بيتكتب سطر بفاعل وrequest id، فالمراجعة تقدر تقول مين غيّره.
تعديل المكعب كان أسهل وكان هيمحي الفرق بين قياس وحكم.

**ملف حالة كشف تشغيل وحش.** `status.json` المرفوع بيسجل 200 طلب و200 خطأ في نفس تشغيل الضغط، فـ27 مللي p95
مش ادعاء أداء. قاعدة الملف المولّد عملت شغلها هنا: خلّت تشغيل مكسور ظاهر بدل ما رقم مكتوب بإيد يغطي عليه.

## الأرقام، مقاسة

| المقياس | الرقم | مصدره |
| --- | --- | --- |
| الاختبارات | 33 (25 unit و8 end-to-end)، صفر فاشل | `status.json`، تشغيل 50415373409 |
| التغطية | 73.1% في statements وbranches وfunctions وlines | ملخص التغطية لنفس التشغيل |
| تشغيل الضغط | 200 طلب، 200 خطأ، p95 = 27 مللي | نفس الملف؛ عدد الأخطاء هو الملاحظة مش الـp95 |
| البيانات المحمّلة | 1,115 فرع × 31 شهر؛ إجمالي EUR 5,873,180,623 | `data/cube.json` والـREADME |
| شهر كمثال | يونيو 2015 بنمو 5%: فعلي EUR 207.4M مقابل مستهدف EUR 199.5M، تحقيق 103.9%، 873 من 1,114 فرع | الـREADME، محسوب من المكعب |

## اللي مش موجود بالقصد

مفيش موديل تنبؤ ولا إسناد: المراجعة بتقارن الفعلي بقاعدة، وشاشة العروض ارتباط والصفحة بتقول كده. مفيش جدول
للداتا في Postgres، يعني مفيش اختبار استعادة. ومفيش بيئة staging بقاعدة بيانات خاصة.
