# تقرير تثبيت هوية HSAAI البصرية

## الهدف

تنفيذ مرحلة **Independent Brand Integration & Design Preservation**
لضمان استخدام الهوية البصرية الجديدة لمنصة:

**HSAAI — Hybrid Sovereign Agentic AI**

وإزالة الارتباطات بالهوية البصرية السابقة، مع المحافظة على
تصميم الواجهة والبنية الهندسية والوظائف الحالية للمنصة.

## الهوية المعتمدة المستهدفة

| العنصر | القيمة الرسمية المستهدفة |
|---|---|
| اسم المشروع | HSAAI |
| الاسم الكامل | Hybrid Sovereign Agentic AI |
| الشعار الأساسي | `apps/web/public/hsaai_official_logo.png` |
| الشعار المتجهي | `apps/web/public/brand/hsaai-logo.svg` |
| رمز المنصة | `apps/web/public/brand/hsaai-symbol.svg` |
| شعار الوضع الفاتح | `apps/web/public/brand/hsaai-logo-light.svg` |
| شعار الوضع الداكن | `apps/web/public/brand/hsaai-logo-dark.svg` |
| أيقونة المساعد | `apps/web/public/brand/hsaai-assistant-circle.png` |
| أيقونة التطبيق | `apps/web/public/brand/hsaai-app-icon.png` |
| أيقونة المتصفح | `apps/web/public/favicon.ico` |
| الهوية الاجتماعية | `apps/web/public/brand/hsaai-social-preview.png` |
| HSAAI Yellow | `#FFC901` |
| HSAAI Black | `#000000` |
| HSAAI White | `#FFFFFF` |
| HSAAI Gold | `#C7A833` |
| Enterprise Slate | `#0F172A` |
| Soft Yellow | `#FFF7CC` |
| Light Surface | `#F8F9FA` |
| Dark Surface | `#121212` |

## الملفات المستهدفة بالتعديل

| الملف | التعديل |
|---|---|
| `apps/web/lib/brand.ts` | تثبيت الشعار الجديد واعتماد Hybrid Sovereign Agentic AI وإزالة legacyLogoPath بعد فحص ارتباطاته |
| `apps/web/tailwind.config.ts` | اعتماد ألوان HSAAI الرسمية وتوحيد semantic brand colors |
| `apps/web/styles/globals.css` | اعتماد utilities رسمية: `hsaai-brand-surface`, `hsaai-brand-panel`, `hsaai-brand-chip`, `hsaai-brand-action` |
| `apps/web/public/brand/*` | استبدال الشعارات والصور والأيقونات القديمة بالأصول الجديدة |
| `apps/web/app/layout.tsx` | تحديث اسم المنصة والوصف والبيانات الوصفية وأيقونة المتصفح |
| صفحات `apps/web/app/*` | توحيد الألوان والخطوط والهوية البصرية الجديدة |
| مكونات `apps/web/components/*` | توحيد badges وactions والأيقونات وعناصر التفاعل |
| `scripts/qa/brand_identity_audit.py` | تحديث الفحص التلقائي للشعار والألوان والتسميات والأصول البصرية |
| `README.md` | اعتماد الشعار والهوية الجديدة |
| `site/` | تحديث الهوية البصرية للموقع التعريفي |
| `docs/` | توحيد الهوية داخل الوثائق الهندسية |

## المشاكل المستهدفة بالمعالجة

| المشكلة | التأثير | الحل |
|---|---|---|
| وجود الشعار السابق | عدم استقلالية الهوية | استبداله بشعار HSAAI الجديد |
| وجود `hsa-logo.jpg` | استمرار الارتباط بالهوية السابقة | إزالة الاعتماد عليه |
| وجود `legacyLogoPath` | إمكانية ظهور الشعار السابق | إزالة الخاصية بعد فحص الارتباطات |
| استخدام `#F0CF3A` | عدم تطابق اللون مع الهوية الجديدة | استبداله بـ `#FFC901` |
| استخدام `#050505` | اختلاف اللون الأسود | استبداله بـ `#000000` |
| استخدام `#F1BC38` | عدم اتساق الألوان | استبداله باللون الرسمي |
| استخدام `hsa-yellow` | استمرار التسمية السابقة | الانتقال إلى `hsaai-primary` |
| استخدام `hsa-black` | استمرار التسمية السابقة | الانتقال إلى `hsaai-black` |
| استخدام `hsa-gold` | عدم توحيد Design Tokens | الانتقال إلى `hsaai-gold` |
| استخدام `hsa-brand-*` | عدم استقلالية نظام التصميم | الانتقال إلى `hsaai-brand-*` |
| وجود ألوان عشوائية | تشتت بصري | اعتماد Brand Design Tokens |
| استخدام ألوان العلامة للحالات التشغيلية | ضعف تمييز الأخطاء والنجاح | المحافظة على Semantic Status Colors |
| غياب الأصول المتجهية | ضعف قابلية التوسع | إنتاج SVG من الشعار المعتمد |
| عدم تحديث أيقونة المساعد | عدم اتساق تجربة المستخدم | اعتماد رمز HSAAI الجديد |
| عدم تحديث Favicon | ظهور الهوية السابقة | اعتماد أيقونة HSAAI |
| عدم توحيد الخطوط | اختلاف المظهر بين الصفحات | اعتماد نظام خطوط عربي وإنجليزي موحد |

## متطلبات المحافظة على التصميم

- عدم تغيير البنية الهندسية للمنصة.
- عدم تغيير الوظائف الحالية.
- عدم تغيير منطق الأعمال.
- عدم تغيير API Contracts.
- عدم تغيير قواعد البيانات.
- عدم تغيير Enterprise RAG.
- عدم تغيير AI Agents أو Multi-Agent Orchestration.
- عدم تغيير أنظمة المصادقة والصلاحيات.
- المحافظة على Arabic RTL وEnglish LTR.
- المحافظة على Light Mode وDark Mode.
- المحافظة على Responsive Design.
- المحافظة على جميع الاختبارات الحالية.
- عدم خفض حدود التغطية البرمجية.
- عدم تعديل تاريخ الإصدارات المنشورة.

## أوامر التحقق

```bash
python scripts/qa/brand_identity_audit.py
```

```bash
cd apps/web
npm run lint
npm run type-check
npm test
npm run build
```

```bash
git diff --check
git status --short
git diff --stat
```

## النتيجة المستهدفة

توحيد الواجهة حول شعار HSAAI الجديد وألوانه الرسمية،
واعتماد هوية بصرية مستقلة وبسيطة واحترافية، تتناسب
مع منصات الذكاء الاصطناعي العالمية.

التصنيف المستهدف بعد اجتياز اختبارات القبول:

**Independent Brand-Locked Enterprise AI Platform**

## Project Identity

**HSAAI — Hybrid Sovereign Agentic AI**

**Private · Hybrid · Sovereign · Agentic · Enterprise**

**Engineering the Future of Sovereign Enterprise Intelligence.**

Founded, Architected & Engineered by:

**Haithim Nasher (هيثم ناشر)**

**Founder, Principal AI Platform Engineer & Lead Architect**

Official Repository:
https://github.com/HSA-AI/HSAAI

Copyright (c) 2026 Haithim Nasher.
All Rights Reserved.