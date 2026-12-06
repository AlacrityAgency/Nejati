# کتابچه ۱: معماری استقرار، بیلد آفلاین و امنیت (`Architecture & Deployment`)

## ۱. نمای کلی معماری (`Air-Gapped On-Premise`)
این سامانه در محیط کاملاً آفلاین روی سرور `Windows Server 2022` مستقر می‌شود و از لایه‌های زیر تشکیل شده است:
* **نقطه ورود یکتا (`Reverse Proxy`):** سرویس `Caddy` روی پورت `443` (`HTTPS`) که پورتال وب (`/`), `API` (`/api/*`), گزارش‌های `PBIRS` (`/reports/*`) و مدل سه‌بعدی `Speckle` (`/speckle/*`) را زیر یک دامنه واحد ارائه می‌دهد.
* **درگاه احراز هویت لبه (`Edge Auth`):** اندپوینت `/internal/auth/verify` در `FastAPI` که نشست کاربر در `Redis 7` را بررسی کرده و هدر امضاشده `X-BIM-User` را برای افزونه `BimPortalCustomAuth` در `PBIRS` صادر می‌کند.
* **پایگاه داده ایزوله (`PostgreSQL 16 + pgvector`):** داده‌های `PostgreSQL` و `Redis` منحصراً روی دیسک بومی لینوکس (`docker volume`) نگهداری می‌شوند و هرگز روی `SMB` قرار نمی‌گیرند.

## ۲. جداسازی فضای پروژه‌ها (`proj_01` تا `proj_10`)
هر پروژه دارای اسکیمای مستقل در `PostgreSQL` و پوشه اختصاصی در مسیر `D:\BIM_Portal_Data\Projects\Proj_XX\` با چهار زیرپوشه `Inbox`، `Staging`، `Versions` و `Artifacts` است.

## ۳. بیلد بسته آفلاین از روی `macOS` (`linux/amd64`)
برای تولید بسته نصاب `.zip` و `.iso` سازگار با سرورهای اینتل/`AMD`، از اسکریپت [build-offline-bundle.sh](file:///Users/dazzle/Desktop/Nejati/scripts/build-offline-bundle.sh) استفاده می‌شود.
