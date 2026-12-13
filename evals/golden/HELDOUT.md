# مجموعة الأسئلة المحجوزة (held-out v1)

**الهدف:** نقيس بعدل إذا إعادة صياغة اللهجة (`app/dialect.py`) تنفع على أسئلة ما شافها اللي كتب القاموس.

**القاموس مجمّد على النسخة `7f09fc71ae83`.** السكربت يطبع البصمة في النتيجة (`dialect-lexicon@...`). لو تغيرت، معناها القاموس تعدّل، والنتيجة ما عادت held-out.

## القواعد
1. **لا تفتح `app/dialect.py`** قبل ما تخلص الكتابة. ولا تشوف `v0.jsonl`.
2. اكتب مثل ما يكتب العميل في الواتساب. عادي تكتب أخطاء إملائية، وبدون همزات، وبكلمات إنجليزية مثل order وrefund.
3. كل صف فيه المادة اللي لازم يطلع منها الجواب (`gold`). شوف عنوانها تحت، واكتب سؤال جوابه فيها.
4. **صياغة مختلفة لكل صف**، مو نفس الجملة بلهجة ثانية.
5. لو سؤال يحتاج مادتين، اكتبهم في `gold` وافصل بينهم بـ `|`.
6. لو ما قدرت تكتب سؤال طبيعي لمادة، خله فاضي. الصفوف الفاضية ما تنحسب.
7. **الأفضل إن شخص ثاني خليجي أو مصري يكتب صفوف لهجته.** واكتب اسمه أو "self" في `note`.

## التشغيل (بعد ما تخلص، وبدون ما تعدّل القاموس)
```bash
python -m evals.retrieval_eval --golden evals/golden/heldout_v1.csv --retriever bm25
python -m evals.retrieval_eval --golden evals/golden/heldout_v1.csv --retriever bm25 --rewrite
python -m evals.retrieval_eval --golden evals/golden/heldout_v1.csv --retriever hybrid
python -m evals.retrieval_eval --golden evals/golden/heldout_v1.csv --retriever hybrid --rewrite
```
النتايج تنكتب في الـ README كجدول "held-out" منفصل. وبعدها، **أي تعديل على القاموس يحتاج مجموعة held-out جديدة.**

## المواد
| id | العنوان |
| --- | --- |
| store/orders#1 | الفاتورة الإلكترونية |
| store/orders#2 | الفاتورة الضريبية للمنشآت |
| store/orders#3 | تعديل الفاتورة |
| store/orders#4 | حالات الطلب |
| store/orders#5 | تعديل الطلب أو العنوان |
| store/orders#6 | ساعات خدمة العملاء |
| store/payments#1 | وسائل الدفع |
| store/payments#2 | التقسيط عبر تابي |
| store/payments#3 | التقسيط عبر تمارا |
| store/payments#4 | الإرجاع في الطلبات المقسطة |
| store/payments#5 | فشل عملية الدفع |
| store/payments#6 | الأسعار والضريبة |
| store/returns#1 | مدة الإرجاع |
| store/returns#2 | المنتجات غير القابلة للإرجاع |
| store/returns#3 | الاستبدال |
| store/returns#4 | تكلفة شحن المرتجع |
| store/returns#5 | مدة الاسترداد |
| store/returns#6 | ضمان المنتجات المعيبة |
| store/returns#7 | إلغاء الطلب قبل الشحن |
| store/shipping#1 | مناطق التوصيل |
| store/shipping#2 | مدة التوصيل |
| store/shipping#3 | رسوم الشحن |
| store/shipping#4 | الدفع عند الاستلام |
| store/shipping#5 | تتبع الشحنة |
| store/shipping#6 | تأخر التوصيل |
| store/shipping#7 | الشحنة التالفة |
