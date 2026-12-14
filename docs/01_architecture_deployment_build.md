# کتابچه ۱: معماری استقرار، بیلد آفلاین و امنیت (`Architecture & Deployment`)

## ۱. نمای کلی معماری (`Air-Gapped On-Premise`)
این سامانه در محیط کاملاً آفلاین روی سرور `Windows Server 2022` مستقر می‌شود و از لایه‌های زیر تشکیل شده است:
* **نقطه ورود یکتا (`Reverse Proxy`):** سرویس `Caddy` روی پورت `443` (`HTTPS`) که پورتال وب (`/`), `API` (`/api/*`), گزارش‌های `PBIRS` (`/reports/*`, `/reportserver/*`) و مدل سه‌بعدی `Speckle` (`/speckle/*`) را زیر یک دامنه واحد ارائه می‌دهد. در صورت استفاده از `IIS ARR`، مسیرهای حساس طبق الگوی [iis_arr_web.config.template](../pbirs_sso/iis_arr_web.config.template) بدون تایید `Edge Auth` مسدود می‌شوند و پورت‌های داخلی (`8080`, `3001`, `8000`) در فایروال ویندوز برای دسترسی خارجی بسته می‌مانند.
* **درگاه احراز هویت لبه (`Edge Auth`):** اندپوینت `/internal/auth/verify` در `FastAPI` که نشست کاربر در `Redis 7` را بررسی کرده و هدر امضاشده `X-BIM-User` (به همراه `X-BIM-Ts`, `X-BIM-Sig`, `X-BIM-Domains`) را برای افزونه `BimPortalCustomAuth` در `PBIRS` صادر می‌کند.
* **پایگاه داده ایزوله (`PostgreSQL 16 + pgvector`):** داده‌های `PostgreSQL` و `Redis` منحصراً روی دیسک بومی لینوکس (`docker volume`) نگهداری می‌شوند و هرگز روی `SMB` قرار نمی‌گیرند.

## ۲. جداسازی فضای پروژه‌ها (`proj_01` تا `proj_10`)
هر پروژه دارای اسکیمای مستقل در `PostgreSQL` و پوشه اختصاصی در مسیر `D:\BIM_Portal_Data\Projects\Proj_XX\` با چهار زیرپوشه `Inbox`، `Staging`، `Versions` و `Artifacts` است.

## ۳. بیلد بسته آفلاین (`linux/amd64`) و نصب ویندوز
* برای تولید بسته نصاب `.zip` و `.iso` سازگار با سرورهای `x86_64`، از اسکریپت [build-offline-bundle.sh](../scripts/build-offline-bundle.sh) استفاده می‌شود که پوشه `pbirs_sso/` را هم‌تراز با مسیر `../pbirs_sso/Caddyfile.template` در `compose/docker-compose.prod.yml` و ایمیج‌های پایه و `speckle/speckle-server:2.20` را در مانیفست بسته ثبت می‌کند.
* اسکریپت [install.ps1](../scripts/install.ps1) در صورت نبود فایل `payload\bim-portal-images-amd64.tar.zst` به صورت خودکار بیلد محلی را از پوشه `source\` انجام می‌دهد و پس از اجرای `provision_projects.py` کاربر اولیه `sysadmin` را با هش `Argon2id` در `core_iam_finops.users` ایجاد می‌کند.
* برای برآورد منابع سخت‌افزاری، لایسنسینگ `PBIRS` و ارزیابی ارائه‌دهندگان ایرانی `LLM` به [کتابچه ۸](08_sizing_pbirs_licensing_llm_eval_fa.md) مراجعه کنید.
