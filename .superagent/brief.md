# Task Contract — پورتال تجاری BIM 4D/5D در Figma

- **Outcome:** طراحی کامل سیستم طراحی (`Design System`) با توکن‌های رنگی، جهت‌یابی `RTL`، تم روشن (`Light`) و تم تیره (`Dark`) و صفحات اصلی پورتال تجاری و سازمانی `BIM 4D/5D` در `Figma`.
- **Audience:** مدیران پروژه، مهندسان برنامه‌ریزی و کنترل پروژه (`4D/5D`)، اپراتورهای داده و مدیران سیستم (`IAM/FinOps/Ops`) در محیط تجاری فارسی.
- **Medium:** فایل `Figma Design` (`RTL`، فونت فارسی، حالت‌های `Light` و `Dark` با `Figma Variables`).
- **Facts:**
  - پروژه شامل صفحات `/` (صفحه اصلی/ورود سریع)، `/login`، `/workspace/[projectCode]` (نمای دوقطبی `PBIRS` + دستیار هوشمند + سوئیچر پروژه)، `/operator/[projectCode]` (وضعیت نسخه‌ها، خطاهای `Ingestion`، انتشار و `Rollback`) و `/admin` (تب‌های `IAM`، `API ایرانی`، `FinOps` و `Ops`) است.
  - زبان سامانه فارسی (`fa-IR`) با جهت `RTL` و اعداد/کدهای فنی در جزایر `LTR` (`tabular-nums`) است.
- **Unknowns:**
  - فونت‌های فارسی موجود در محیط `Figma` (نیازمند بررسی با `listAvailableFontsAsync`).
- **Acceptance Criteria:**
  1. کالکشن متغیرهای `Color` با دو مد `Light` و `Dark` و کالکشن `Layout & Spacing` (شامل جهت `RTL`، فواصل، شعاع گوشه‌ها) با اسکوپ‌های دقیق و `codeSyntax`.
  2. صفحه `01 · Design System & Tokens (Light / Dark)` شامل پالت رنگی، تایپوگرافی، کامپوننت‌های پایه (دکمه، ورودی، کارت `KPI`، تب، بج وضعیت، سوییچر تم و پروژه).
  3. صفحه `02 · Workspace & Auth (Light + Dark)` شامل صفحات ورود (`Login`) و فضای کاری دوقطبی (`Split-View Workspace`: گزارش `PBIRS` + دستیار هوشمند `AI`) در هر دو تم روشن و تیره.
  4. صفحه `03 · Operator & Admin Console (Light + Dark)` شامل کنسول اپراتور (`Ingestion & Publish/Rollback`) و پنل مدیریت مرکزی (`IAM / FinOps / Ops`) در هر دو تم روشن و تیره.
  5. بازبینی بصری با `screenshot()` برای اطمینان از خوانایی، کنتراست، چیدمان `RTL` و نبود هم‌پوشانی یا بریدگی.
