# وایت‌پیپر معماری، طراحی سیستم و طرح استقرار پورتال خصوصی و دستیار هوشمند مدیریت پروژه (`BIM 4D/5D`)

**نسخه سند:** ۴.۰ (طرح جامع و اصلاح‌شده مهندسی؛ منطبق با کالبدشکافی فایل واقعی `.pbix`، اسکیمای اصلاح‌شده `PostgreSQL 16`، موتور `Flux v0.7.0`، پشته `OCR/RAG` روی `CPU`، استقرار قابل ممیزی `Docker Compose` و دروازه `PoC` پیش از قرارداد)

**بستر هدف:** `Windows Server 2022` (داخلی / `On-Premises`) + پشته آفلاین `Docker Compose` + اسکریپت‌های شفاف و قابل ممیزی `PowerShell`

**محیط توسعه و بیلد:** ساخت بسته آفلاین و `Cross-Compilation` خودکار ایمیج‌های `linux/amd64` از روی `macOS` (بدون نیاز به دسترسی به سرور کارفرما)

**رویکرد کلیدی:** ایزوله‌سازی مطلق چندپروژه‌ای (۱۰+ فضا)، بازطراحی امن گزارش واقعی `.pbix` (حذف وابستگی `bim2bi.ir` و توکن‌های خام)، جداسازی دیتای `PostgreSQL` از `SMB`، دقت ۱۰۰٪ عددی، بهینه‌سازی توکن مبتنی بر هسته متن‌باز `Flux v0.7.0` و عملیات مستقل بدون دسترسی پیمانکار (`Zero-SSH`)

---

## ۱. چکیده مدیریتی (`Executive Summary`)

این سند نقشه راه فنی، معماری نرم‌افزار، یافته‌های ممیزی فایل واقعی گزارش کارفرما، اسکیمای پایگاه داده، سازوکارهای امنیتی، موتور بهینه‌سازی مصرف توکن، پشته بومی پردازش فارسی روی `CPU` و چرخه استقرار، به‌روزرسانی، بکاپ، بازیابی و حذف **«پورتال خصوصی و دستیار مدیریت پروژه ساختمانی مبتنی بر `BIM 4D/5D`»** را تشریح می‌کند. هدف این سامانه ایجاد یک محیط کاری یکپارچه، سریع و کاملاً خصوصی بر روی زیرساخت داخلی کارفرماست که در آن:

1. **اپراتور پروژه** بدون درگیری با پیچیدگی‌های فنی دیتابیس، خط فرمان یا کدنویسی، صرفاً فایل‌های دوره جدید پروژه (شامل زمان‌بندی مستقیم `.mpp`، فایل‌های مالی `Excel/CSV`، خروجی‌های معتبر `Power Query`، اسناد متنی و اسکن‌شده `PDF` و مدل‌های `BIM`) را در پوشه اشتراکی اختصاصی همان پروژه در ویندوز کپی-پیست کرده، وضعیت اعتبارسنجی را بررسی و نسخه معتبر را منتشر می‌کند.

2. **مدیران و کارشناسان مجاز** با یک بار ورود امن (`HTTPS` / `SSO`)، در نمای دسکتاپ **دو-سوم صفحه** را به گزارش‌های تعاملی `Power BI Report Server` (همراه با ویژوال‌های سه‌بعدی `BIM` بومی‌سازی‌شده و بدون نشت اینترنتی) و **یک-سوم صفحه** را به دستیار هوشمند فارسی همان پروژه اختصاص‌یافته می‌بینند.

3. **دستیار هوشمند مبتنی بر هسته `Flux v0.7.0`** با تکیه بر داده‌های نسخه‌دار `PostgreSQL` (منطبق بر کدگذاری `CATxx` و تقویم شنبه‌محور داشبورد)، کوئری‌های فقط‌خواندنی کنترل‌شده و موتور بازیابی هیبریدی اسناد محلی (`FTS` + `pgvector` روی `CPU`)، پاسخ‌هایی مستند با تفکیک شفاف **«عدد محاسبه‌شده»**، **«متن سند»** و **«برداشت تحلیلی»** ارائه می‌دهد، جداول، نمودارها و فایل‌های اکسل ۱۰۰٪ دقیق می‌سازد و پیش‌نویس‌های قابل ویرایش درخواست خرید و مکاتبات قراردادی را با ویرایش جراحی کم‌مصرف تولید می‌کند.

4. **استقرار و راهبری شفاف، سبک و قابل ممیزی (`Zero-SSH`):** کل سامانه در قالب **بسته آفلاین استاندارد `Docker Compose` + اسکریپت‌های شفاف و قابل ممیزی `PowerShell` + پنل وب راهبری و عیب‌یابی درون پورتال** (در یک فایل ایمیج آفلاین `.iso` یا آرشیو `.zip` دارای `SHA256SUMS`) به همراه سورس‌کد کامل تحویل می‌شود تا مدیر کارفرما بدون کوچک‌ترین نیاز به دسترسی پیمانکار، بدون تکیه بر ابزارهای بسته و بدون پیچیدگی نگهداری نصاب‌های اجرایی اختصاصی، عملیات نصب، ارتقا، بکاپ، بازیابی و حذف ایمن را انجام دهد.

---

## ۲. اصول بنیادین و خط قرمزهای طراحی (`Design Mandates`)

معماری این سامانه بر پایه ۹ اصل تغییرناپذیر بنا شده است:

1. **قرنطینه مطلق فضاهای پروژه (`Strict Multi-Tenancy`):** مدیریت پورتفولیو به معنای میزبانی حداقل ۱۰ فضای کاری کاملاً مجزا در یک سامانه است، نه ادغام یا تحلیل بین پروژه‌ها. پوشه ورودی، حساب‌ها، مجوزها، دیتابیس، آرشیو نسخه‌ها، ایندکس جست‌وجو، کش، تاریخچه چت و خروجی‌های هر پروژه در سمت سرور به طور کامل ایزوله هستند.

2. **حاکمیت داده و محرمانگی (`Data Sovereignty`):** تمامی فایل‌ها، تاریخچه، نسخه‌ها و نمایه‌ها روی زیرساخت داخلی کارفرما نگهداری می‌شوند. از `Power BI Service` ابری (`app.powerbi.com`) یا `Fabric` استفاده نمی‌شود، هیچ داده‌ای بدون مجوز کتبی به بیرون ارسال نمی‌گردد و در تحلیل‌های تازه تنها چکیده محاسبه، بخش مرتبط سند و حداقل سابقه لازم به `API` رسمی ارائه‌دهنده معتبر ایرانی ارسال می‌شود.

3. **تطابق ۱۰۰٪ اعداد و حذف توهم محاسباتی:** مدل زبانی (`LLM`) هرگز مجاز به انجام محاسبات ریاضی ذهنی یا تایپ مستقیم اعداد درون کد نمودارها نیست. اعداد داشبورد `Power BI` و پاسخ‌های چت‌بات از یک لایه داده نسخه‌دار واحد تغذیه می‌شوند تا در شاخص، نسخه، فیلتر، نرخ تسعیر ارز و تاریخ برش یکسان، برابری کامل و قابل بازبینی داشته باشند.

4. **بهره‌وری سخت‌افزاری روی `CPU` (بدون پیش‌نیاز `GPU`):** کلیه پردازش‌های فایل، استخراج `.mpp`، موتور `OCR` فارسی، نمایه‌سازی افزایشی اسناد، استخراج بردارهای معنایی (`Embedding`) و رندر سمت سرور نمودارها بر روی **`CPU` سرور کارفرما** و در صف‌های پس‌زمینه اجرا می‌شوند.

5. **مهندسی کاهش توکن و ممیزی شفاف مبتنی بر `Flux v0.7.0`:** بهینه‌سازی مصرف توکن و رعایت سقف زمان پاسخ (`SLA`) شرط ذاتی پذیرش محصول است. بازخوانی خروجی‌های ذخیره‌شده **صفر فراخوانی `API`** دارد، رشد حجم آرشیو به رشد متناسب توکن منجر نمی‌شود و درصد کاهش مصرف توکن با تفکیک دقیق «مصرف قطعی `API`» از «برآورد خط مبنا» و جداسازی فراخوانی‌های نامعلوم در پنل مدیریت نمایش داده می‌شود.

6. **پایداری در برابر قطعی سرویس بیرونی (`Offline Resilience`):** قطع شدن یا تعویض `API` هوش مصنوعی و یا رسیدن یک پروژه به سقف بودجه توکن، صرفاً فراخوانی‌های پولی جدید همان پروژه را متوقف می‌کند و هیچ اختلالی در گزارش‌های `Power BI`، ورود فایل، محاسبات قطعی، تاریخچه چت، خروجی‌های ذخیره‌شده یا سایر پروژه‌ها ایجاد نمی‌کند.

7. **انتشار اتمی و بازگشت سریع نسخه (`Atomic Publish & Rollback`):** فایل ناقص، خطای اعتبارسنجی یا شکست عملیات `Refresh` در `Power BI` هرگز نسخه سالم جاری را تغییر نمی‌دهد، گزارش و چت دو نسخه متفاوت را بی‌هشدار نمایش نمی‌دهند و بازگشت فوری به آخرین نسخه سالم همواره در دسترس است.

8. **مرز صفر دسترسی پیمانکار (`Zero-SSH Policy`):** مجری در هیچ مرحله‌ای (نصب، تست، آپدیت، عیب‌یابی یا پشتیبانی) به محیط لینوکسی/ویندوزی داخلی، `SSH`، کانتینرها، مخازن یا کلیدهای کارفرما دسترسی ندارد.

9. **مالکیت کامل و عدم وابستگی (`Zero Vendor Lock-in`):** تحویل کامل سورس‌کد سفارشی (پورتال، دستیار، موتور `Flux` بومی‌شده، افزونه `SSO` و اسکریپت‌های استقرار) با حق راهبری، تغییر و سپردن تعمیر به شخص ثالث، جداسازی کامل لایه اتصال `API` و پرهیز از هرگونه وابستگی به رجیستری یا حساب شخصی مجری.

---

## ۳. معماری استقرار روی `Windows Server 2022`، جداسازی ذخیره‌سازی و مدیریت همزمانی

از آنجا که سامانه باید همزمان میزبان سرویس بومی ویندوزی **`Power BI Report Server` (`PBIRS`)** و پشته استاندارد **`Docker Compose`** باشد، استفاده از `Docker Desktop` (به دلیل عدم پشتیبانی روی `Windows Server`) یا `WSL2` خام (به دلیل وابستگی به نشست لاگین کاربر) رد می‌شود. همچنین برای حذف ریسک نبود **`Nested Virtualization`** در سرورهای مجازی‌شده کارفرما، دو آرایش استقرار شفاف تعریف می‌شود:

* **آرایش الف (پیشنهادی و اولویت اول):** استقرار یک ماشین مجازی لینوکسی مستقل (میزبان `Docker Compose`، `PostgreSQL 16`، `Redis`، ورکرهای `Celery` و سرور داخلی `Speckle`) در کنار ماشین مجازی `Windows Server 2022` (میزبان `PBIRS` و درگاه `Reverse Proxy`) بر روی زیرساخت مجازی‌سازی موجود کارفرما (`ESXi` / `Hyper-V`). این آرایش هیچ نیازی به `Nested Virtualization` ندارد و پایدارترین عملکرد را ارائه می‌دهد.
* **آرایش ب (در صورت وجود صرفاً یک سرور فیزیکی واحد):** استقرار `Windows Server 2022` روی سخت‌افزار فیزیکی به همراه یک ماشین مجازی لینوکسی سبک مبتنی بر `Hyper-V` در دل همان سرور، مشروط به تأیید فعال بودن مجازی‌سازی سخت‌افزاری (`VT-x` / `AMD-V`) در مرحله پیش‌پرواز.

### ۳.۱. دیاگرام معماری زیرساخت و مرز قطعی لایه‌های ذخیره‌سازی

> [!IMPORTANT]
> **خط قرمز ذخیره‌سازی (`PostgreSQL` هرگز روی `SMB` قرار نمی‌گیرد):** اجرای موتور `PostgreSQL`، ایندکس‌های `pgvector`/`FTS` یا دیتابیس `Redis` روی فایل‌سیستم شبکه `SMB/CIFS` ویندوز به دلیل نبود تضمین `fsync` و قفل‌گذاری `POSIX` خطر **خرابی دیتابیس** و افت شدید کارایی دارد. بنابراین لایه ذخیره‌سازی به‌طور کامل به دو بخش مجزا تفکیک می‌شود: (۱) **دیسک بومی لینوکس (`ext4` روی `VHDX` اختصاصی یا دیسک محلی `VM` لینوکس)** برای داده‌های پایگاه داده و کش، و (۲) **پوشه اشتراکی ویندوز (`SMB`)** صرفاً برای فایل‌های ورودی اپراتور، خروجی‌های `Artifacts` و فایل‌های بکاپ منطقی (`pg_dump` / `pgBackRest`).

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                       زیرساخت داخلی کارفرما (On-Premises Infrastructure)               │
│                                                                                        │
│  ┌───────────────────────────────────────┐   ┌──────────────────────────────────────┐  │
│  │ Windows Server 2022 (PBIRS Host)      │   │ Linux VM / Hyper-V Appliance (Docker)│  │
│  │                                       │   │                                      │  │
│  │ • Reverse Proxy & TLS (IIS ARR/Caddy) │   │ • Portal UI (Next.js: 2/3 + 1/3)     │  │
│  │   [Edge Session Check vs Redis] ──────┼──▶│ • Core API, RBAC & Flux v0.7.0       │  │
│  │ • Power BI Report Server + SQL Server │◀──┼── (FastAPI / Python 3.12)            │  │
│  │   (Dedicated Folder/PBIX per Project  │   │ • Celery CPU Workers (MPXJ,          │  │
│  │    + Custom SSO Extension)            │   │   PaddleOCR ONNX, ECharts SSR/Sharp) │  │
│  └──────────────────┬────────────────────┘   │ • Self-Hosted Speckle Server         │  │
│                     │                        └──────────┬──────────────────┬────────┘  │
│                     │                                   │                  │           │
│                     ▼                                   ▼ (SMB Polling)    ▼ (Native)  │
│  ┌──────────────────────────────────────────┐  ┌────────────────────────────────────┐  │
│  │ D:\BIM_Portal_Data (Windows Storage / SMB)│  │ Linux Native Block Disk (ext4/VHDX)│  │
│  │ ├── Projects\{Proj_01..10}\{Inbox,       │  │ ├── PostgreSQL 16 (Schemas + RLS   │  │
│  │ │     Staging, Versions, Artifacts}      │  │ │     + pgvector HNSW + FTS GIN)   │  │
│  │ ├── Backups\ (pg_dump, PBIRS Keys, Conf) │  │ ├── Redis AOF (Sessions & Queues)  │  │
│  │ └── Diagnostics\ ([REDACTED] Bundles)    │  │ └── Speckle Objects & ONNX Cache   │  │
│  └──────────────────────────────────────────┘  └────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

نکته فنی رصدگر پوشه: به دلیل اینکه مکانیزم `inotify` لینوکس روی اشتراک‌های `SMB` ویندوز رویدادها را پایدار دریافت نمی‌کند، رصدگر پوشه `Inbox` بر پایه **`Polling` کنترل‌شده + بررسی پایداری اندازه/زمان تغییر فایل و قفل نوشتن ویندوز** پیاده‌سازی می‌شود.

### ۳.۲. مدیریت همزمانی کاربران و تفکیک بار پردازشی روی `CPU`

برای ارائه سرویس همزمان به چندین کاربر بدون افت سرعت پاسخ‌گویی روی `CPU`، بار سیستم به دو مسیر کاملاً مجزا تقسیم می‌شود:

* **مسیر سریع و بلادرنگ (`Fast Path` - اولویت بالای `CPU`):** شامل نمایش پورتال، احراز هویت در درگاه، استریم پاسخ‌های چت‌بات، کوئری‌های سبک فقط‌خواندنی و رندر نمودارهاست. با استفاده از `Connection Pooling` در دیتابیس و مدیریت نشست در `Redis`، کاربران همزمان بدون قفل شدن سرور سرویس می‌گیرند.
* **مسیر سنگین پس‌زمینه (`Slow Path` - محدودشده با سهمیه `CPU`):** به محض کپی شدن فایل‌ها در پوشه ویندوز، عملیات خوانش فایل‌های سنگین `.mpp`، اجرای `OCR` روی `PDF`های اسکن‌شده، تولید بردارهای معنایی روی `CPU` و نمایه‌سازی افزایشی در صف `Redis`/`Celery` قرار می‌گیرند. سهمیه پردازنده این ورکرها در `Docker Compose` به سقف مشخصی (مثلاً ۴۰ تا ۵۰ درصد هسته‌های `CPU` از طریق `cpus` و کنترل همزمانی ورکرها) محدود می‌شود تا پردازش فایل‌های حجیم هرگز باعث کندی داشبورد یا افزایش زمان پاسخ چت مدیران نشود. وضعیت پیشرفت و زمان تقریبی آماده‌شدن کارهای پس‌زمینه به صورت زنده به کاربر نمایش داده می‌شود.

### ۳.۳. برآورد سخت‌افزار مورد نیاز سرور (جهت اعلام پیش از توافق)

برای پشتیبانی از حداقل ۱۰ فضای پروژه با ظرفیت ورودی ۵ گیگابایت در هر پروژه ($10 \times 5\text{ GB} = 50\text{ GB}$ ورودی پایه) به همراه نگهداری نسخه‌های قبلی، ایندکس‌ها، سرور محلی `Speckle`، دیتابیس‌ها و بکاپ:

* **پردازنده (`CPU`):** حداقل ۱۶ هسته و پیشنهادی ۲۴ هسته پردازشی (`x86_64`) با پشتیبانی `AVX2` (جهت سرعت‌بخشی به استنتاج `ONNX` روی `CPU`).
* **حافظه رم (`RAM`):** ۶۴ گیگابایت (تخصیص حدود ۲۴ گیگابایت به میزبان ویندوز، `SQL Server` و `PBIRS` و ۴۰ گیگابایت به ماشین لینوکسی `Docker`، مدل‌های `OCR/Embedding` و صف پردازش اسناد).
* **فضای دیسک (`Storage`):** حداقل ۱.۵ تا ۲ ترابایت حافظه پرسرعت `SSD/NVMe` (تفکیک درایو `C:\` برای سیستم‌عامل و فایل‌های اجرایی، درایو `D:\` برای فایل‌های پروژه و بکاپ، و دیسک بومی لینوکس `ext4`/`VHDX` برای دیتای `PostgreSQL` و ایندکس‌ها).

---

## ۴. کالبدشکافی فنی و ممیزی امنیتی فایل واقعی `.pbix` کارفرما

بررسی عمیق ساختار باینری و فایل‌های تعریف داخلی گزارش فعلی کارفرما (و لینک عمومی `app.powerbi.com/view` متناظر با آن) جزئیات دقیقی از مدل داده موجود و **۶ ریسک بحرانی امنیتی و فنی** را آشکار می‌سازد که برنامه اصلاح آن‌ها در معماری لحاظ شده است.

### ۴.۱. نقشه صفحات و ساختار مدل داده فعلی در فایل `.pbix`

فایل گزارش موجود شامل **۶ صفحه تحلیلی (`1280x720`)**، **۵۷ ویژوال** و **۱۴ جدول در `DataModel`** است:

| نام صفحه در فایل | تعداد ویژوال | محور تحلیلی فعلی | جداول و متریک‌های کلیدی متصل |
| :--- | :---: | :--- | :--- |
| **`CASH FLOW-STR`** *(پیش‌فرض)* | ۱۳ | جریان نقدینگی ۵ بعدی سازه و تسعیر ارز | نمایشگر سه‌بعدی `BIM`، اسلایسر نرخ یورو (`Euro Rate (k Tomans)`)، تقویم میلادی/شمسی (`Jalali_1`)، جریان نقدی دوره‌ای و تجمعی تعدیل‌شده (`Adjusted Total Cost MRls`) و هزینه پویا به یورو (`Total Cost Dynamic EUR`) |
| **`STR`** | ۱۱ | کنترل ۴ بعدی احجام و زمان‌بندی سازه | نمایشگر سه‌بعدی متصل به `STR.Object IDs`، موقعیت خرد (`CAT03(Micro Location)`)، بسته‌های کاری (`CAT04(Work Package)`)، وزن روزانه و تجمعی هفتگی بر مبنای شنبه‌ها (`Daily Weight PV`) و احجام طراحی (`CAT09(Design Quantity)`) |
| **`Page 1`** | ۱۰ | تحلیل وزنی سیستم‌ها | جدول فارسی `سیستم`، ۳ اسلایسر دارای تعامل سفارشی (`visualInteractions`)، ۴ کارت شاخص و ۳ نمودار درختی (`Treemap`) از ضریب وزنی برنامه (`WF PV`) بر اساس `Task Name` |
| **`Window Wall`** | ۹ | کنترل ۴ بعدی احجام نمای پنجره‌ای | نمایشگر سه‌بعدی `BIM`، اسلایسر تاریخ شروع (`task_start`)، جدول المان‌ها، کارت نوع و سایز (`CAT05(Size)`) و نمودارهای احجام طراحی |
| **`Heavy Substructure`** | ۹ | کنترل ۴ بعدی زیرسازه سنگین | نمایشگر سه‌بعدی `BIM`، اسلایسر `task_start`، کارت‌های واحد (`CAT06(Unit)`) و سایز و نمودارهای احجام فونداسیون/زیرسازه |
| **`Page 2`** | ۵ | منحنی پیشرفت هفتگی برنامه (`PV`) | نمودار ترکیبی میله‌ای-خطی وزن روزانه و جمع تجمعی هفتگی در شنبه‌ها (`DATES.Saturday`) همراه با کارت‌های تاریخ شمسی بازه |

### ۴.۲. شش یافته امنیتی، زیرساختی و داده‌ای (همراه با برنامه اصلاح)

| ردیف | یافته حاصل از کالبدشکافی لینک و فایل `.pbix` | ریسک قراردادی و فنی | اقدام اصلاحی قطعی در معماری پورتال |
| :---: | :--- | :--- | :--- |
| **۱** | **انتشار عمومی فعلی با `Publish to Web`:** لینک فعلی روی کلود مایکروسافت بدون احراز هویت برای هر دارنده لینک در اینترنت قابل مشاهده است. | نقض صریح ممنوعیت عمومی شدن گزارش و ممنوعیت استفاده از `Power BI Service` ابری. | حذف کامل لینک ابری و انتقال گزارش به **`Power BI Report Server` خصوصی** پشت درگاه `HTTPS` و `SSO` داخلی. |
| **۲** | **ذخیره‌سازی با فرمت جدید ابری (`PBIR v2.0` / `2026.08`):** فایل از کلود خروجی گرفته شده و ساختار پوشه‌ای جدید `Report/definition/*.json` همراه با ویژوال جدید `cardVisual` دارد. | عدم پشتیبانی و عدم باز شدن مستقیم فرمت `PBIR` در `Power BI Desktop (Optimized for Report Server)` و `PBIRS` روی ویندوز سرور. | بازگردانی و ذخیره‌سازی استاندارد قالب در نسخه دقیق **`Power BI Desktop (Optimized for Report Server)`** در فاز `PoC` و اتصال مستقیم منابع داده به `View`های `PostgreSQL`. |
| **۳** | **افشای سرور بیرونی `bim2bi.ir` و ذخیره توکن خام (`Plaintext`):** در هر ۴ ویژوال سه‌بعدی (`SynchronizedPowerBiVisual v3.0.0`)، استریم مدل‌های `Revit` به `https://bim2bi.ir` متصل بوده و **توکن‌های احراز هویت فعال و ایمیل شخصی به صورت متن خوانا** درون `visual.json` ذخیره شده‌اند. | نقض مستقیم شرط «عدم ذخیره خوانای رمزها» و «عدم ارتباط یا خروج داده به سرویس بیرونی بدون مجوز کتبی». | پاک‌سازی کامل توکن‌ها و ایمیل هاردکدشده از فایل `.pbix`، استقرار **سرور داخلی `Self-Hosted Speckle`** در پشته داکر کارفرما و هدایت ترافیک ویژوال سه‌بعدی به شبکه داخلی با توکن‌های محدود به پروژه (با اخذ تأیید کتبی کارفرما). |
| **۴** | **تله‌متری و فراخوانی‌های اینترنتی پنهان در ویژوال سه‌بعدی:** کد بسته‌بندی‌شده `SynchronizedPowerBiVisual` به `analytics.speckle.systems/track`، `releases.speckle.dev` و دامنه‌های بیرونی درخواست می‌فرستد. | نشت متادیتای کاربری به بیرون و یا شکست بارگذاری فونت/مدل در شبکه داخلی ایزوله (`Air-Gapped`). | استفاده از بیلد متن‌باز پاک‌سازی‌شده ویژوال `Speckle` (حذف تله‌متری) + مسدودسازی دامنه‌های بیرونی در لایه `Reverse Proxy` / `CSP` و میزبانی محلی فایل‌های استاتیک. |
| **۵** | **شکاف بزرگ داده بین `PBIX` فعلی و الزامات دستیار هوشمند:** فایل فعلی صرفاً شامل احجام طراحی (`Design Quantity`)، برآورد اولیه هزینه و برنامه (`PV`) است (حتی جدول `TaskDailyWeights EV` در هیچ نموداری استفاده نشده) و فاقد مقادیر قراردادی، کارکرد ثبت‌شده، تأییدشده مشاور، پرداخت، خرید و اسناد است. | عدم امکان پاسخ‌گویی به سؤالات `5D`، صورت‌وضعیت، تدارکات و سؤال مرجع پذیرش صرفاً با تکیه بر داده‌های فعلی `PBIX`. | طراحی اسکیمای کامل زنجیره `4D/5D/Procurement/Docs` همراه با جداول نگاشت چند-به-چند در `PostgreSQL` (بخش ۵ این سند) و قرارداد ورود داده (بخش ۷.۳). |
| **۶** | **باگ مرجع‌دهی فیلتر در صفحه `Heavy Substructure`:** بررسی مستقیم نشان داد در دو ویژوال این صفحه، فیلتر و `Tooltip` به اشتباه به ستون `Window Wall.Type` متصل مانده‌اند. | ایجاد مغایرت عددی بین نمایش جدول داشبورد و محاسبه دقیق چت‌بات در تست پذیرش. | مستندسازی و اصلاح اتصال فیلد به `Heavy Substructure.Type` در نسخه بازنگری‌شده `.pbix` با هماهنگی کارفرما. |

---

## ۵. طراحی دقیق اسکیمای پایگاه داده `PostgreSQL 16` (منطبق بر مدل `CATxx` و موتور `Flux`)

برای تضمین همزمان **قرنطینه ۱۰+ پروژه**، **برابری ۱۰۰٪ عدد داشبورد و چت‌بات** (از جمله منطق تقویم شنبه‌محور و نرخ پویا یورو در صفحه `CASH FLOW-STR`)، **جلوگیری از دوبارشماری در کوئری‌های ترکیبی** و **نمایه‌سازی افزایشی اسناد بدون تکثیر بردارها**، پایگاه داده `PostgreSQL 16` با ساختار دو-سطحی زیر پیاده‌سازی می‌شود:

1. **اسکیمای مرکزی کنترلی (`core_iam_finops`):** صرفاً نگهدارنده حساب‌های کاربری، نقش‌ها، کلیدهای هش‌شده، تنظیمات امن `API` ایرانی، دفتر کل بودجه دوره‌ای و رسیدهای ممیزی توکن `Flux v0.7.0` و لاگ‌های امنیتی (فاقد هرگونه سند یا عدد مهندسی پروژه).
2. **اسکیمای ایزوله به ازای هر فضای پروژه (`proj_01` تا `proj_10` و بالاتر) همراه با `Row-Level Security` (`RLS`):** هر پروژه دارای جداول نسخه‌دار (`version_id`)، جداول نگاشت چند-به-چند، مخزن اسناد مبتنی بر هش محتوا (`Content-Addressed`)، تاریخچه چت ایزوله و `View`های معنایی فقط‌خواندنی مختص به خود است.

### ۵.۱. اسکریپت مرجع ساختار جداول هسته مرکزی (`core_iam_finops`)

```sql
CREATE SCHEMA IF NOT EXISTS core_iam_finops;

-- ۱. جدول فضاهای پروژه مستقل (حداقل ۱۰ فضای فعال در زمان تحویل)
CREATE TABLE core_iam_finops.projects (
    project_id          UUID PRIMARY KEY,
    project_code        VARCHAR(32) UNIQUE NOT NULL, -- e.g., 'proj_01' .. 'proj_10'
    db_schema_name      VARCHAR(63) UNIQUE NOT NULL,
    project_title_fa    VARCHAR(200) NOT NULL,
    inbox_unc_path      TEXT NOT NULL,               -- مسیر پوشه اشتراکی ویندوز (SMB)
    pbirs_report_path   TEXT NOT NULL,               -- مسیر اختصاصی گزارش پروژه در PBIRS
    input_quota_bytes   BIGINT NOT NULL DEFAULT 5368709120, -- 5 GB ورودی پایه هر پروژه
    active_version_id   UUID NULL,                   -- اشاره‌گر اتمی به نسخه سالم جاری
    speckle_project_id  VARCHAR(64) NULL,            -- شناسه پروژه در سرور داخلی Speckle
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ۲. جدول کاربران سامانه (بدون ذخیره متن خوانای رمز یا نمایش مجدد)
CREATE TABLE core_iam_finops.users (
    user_id                 UUID PRIMARY KEY,
    username                VARCHAR(64) UNIQUE NOT NULL,
    password_argon2_hash    TEXT NOT NULL,
    must_change_password    BOOLEAN NOT NULL DEFAULT TRUE, -- اجبار تغییر رمز موقت در اولین ورود
    is_system_admin         BOOLEAN NOT NULL DEFAULT FALSE,
    is_active               BOOLEAN NOT NULL DEFAULT TRUE,
    session_epoch           INT NOT NULL DEFAULT 1,        -- افزایش برای قطع آنی نشست‌های فعال در Redis و Proxy
    created_by              UUID REFERENCES core_iam_finops.users(user_id),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ۳. ماتریس مجوز پروژه و محدودیت حوزه داده (افقی + عمودی)
CREATE TABLE core_iam_finops.project_memberships (
    project_id      UUID REFERENCES core_iam_finops.projects(project_id),
    user_id         UUID REFERENCES core_iam_finops.users(user_id),
    role_code       VARCHAR(20) NOT NULL CHECK (role_code IN ('MANAGER', 'OPERATOR', 'VIEWER')),
    allowed_domains TEXT[] NOT NULL DEFAULT ARRAY['4D_PLANNING','5D_COST','PROCUREMENT','CONTRACTS_DOCS'],
    granted_by      UUID NOT NULL REFERENCES core_iam_finops.users(user_id),
    granted_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at      TIMESTAMPTZ NULL,
    PRIMARY KEY (project_id, user_id)
);

-- ۴. پیکربندی اتصال ارائه‌دهنده ایرانی منتخب کارفرما (قابل تعویض از پنل ادمین بدون تغییر سورس)
CREATE TABLE core_iam_finops.llm_providers (
    provider_code           VARCHAR(50) PRIMARY KEY,
    display_name_fa         VARCHAR(120) NOT NULL,
    base_url                TEXT NOT NULL,
    encrypted_api_key       BYTEA NOT NULL,          -- رمزنگاری با کلید محلی سرور (غیرقابل نمایش پس از ثبت)
    fast_model_name         VARCHAR(80) NOT NULL,    -- مدل سریع/اقتصادی برای مسیر ساده
    primary_model_name      VARCHAR(80) NOT NULL,    -- مدل دقیق برای سؤالات ترکیبی و مرجع
    tokenizer_calibration   NUMERIC(6,4) NOT NULL DEFAULT 1.0000, -- ضریب تطبیق توکن فارسی با tiktoken
    rate_in_micros_per_1k   BIGINT NOT NULL,
    rate_out_micros_per_1k  BIGINT NOT NULL,
    is_active               BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ۵. دفتر کل بودجه دوره‌ای مستقل هر پروژه بر پایه واحد صحیح ریال-میکرو (الگوی SharedBudget در Flux v0.7.0)
CREATE TABLE core_iam_finops.flux_project_budgets (
    project_id          UUID NOT NULL REFERENCES core_iam_finops.projects(project_id),
    period_key          VARCHAR(16) NOT NULL,        -- e.g., '1405-09' (دوره ماهانه یا بازه مصوب)
    period_start        DATE NOT NULL,
    period_end          DATE NOT NULL,
    cap_micros          BIGINT NOT NULL,             -- سقف بودجه مستقل پروژه در این دوره
    spent_micros        BIGINT NOT NULL DEFAULT 0,   -- مصرف قطعی تسویه‌شده با رسید API
    reserved_micros     BIGINT NOT NULL DEFAULT 0,   -- رزرو در جریان پیش از ارسال درخواست
    unknown_micros      BIGINT NOT NULL DEFAULT 0,   -- مصرف نامعلوم بلوکه‌شده (Timeout/خطای شبکه)
    review_floor_micros BIGINT NOT NULL DEFAULT 0,   -- حاشیه امن بازبینی
    hard_stop_reached   BOOLEAN GENERATED ALWAYS AS (
        (spent_micros + reserved_micros + unknown_micros) >= cap_micros
    ) STORED,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (project_id, period_key)
);

-- ۶. رسیدهای ممیزی فراخوانی و محاسبه درصد کاهش توکن Flux (جدول فقط‌افزودنی)
CREATE TABLE core_iam_finops.flux_call_receipts (
    receipt_id              UUID PRIMARY KEY,
    project_id              UUID NOT NULL REFERENCES core_iam_finops.projects(project_id),
    period_key              VARCHAR(16) NOT NULL,
    user_id                 UUID NOT NULL REFERENCES core_iam_finops.users(user_id),
    version_id              UUID NULL,
    call_category           VARCHAR(30) NOT NULL CHECK (
        call_category IN ('CHAT', 'PAID_INDEXING', 'RETRY_ESCALATION', 'ZERO_TOKEN_ARTIFACT_OPEN')
    ),
    settlement_status       VARCHAR(20) NOT NULL CHECK (
        settlement_status IN ('RESERVED', 'SETTLED', 'HELD_UNKNOWN', 'RECONCILED', 'ZERO_CALL')
    ),
    provider_code           VARCHAR(50) NOT NULL,
    model_name              VARCHAR(80) NOT NULL,
    -- شمارش‌های خط مبنای محلی با کش آفلاین tiktoken (برچسب صریح: برآوردی)
    raw_baseline_in_local   INT NOT NULL DEFAULT 0,
    flux_rendered_in_local  INT NOT NULL DEFAULT 0,
    full_rewrite_out_est    INT NOT NULL DEFAULT 0,
    saved_artifact_tokens   INT NOT NULL DEFAULT 0,
    -- اعداد رسمی برگشتی از API (برچسب صریح: قطعی؛ NULL در حالت نامعلوم یا صفر-فراخوانی)
    provider_input_tokens   INT NULL,
    provider_cached_tokens  INT NULL,
    provider_output_tokens  INT NULL,
    -- Snapshot نرخ واحد در لحظه رزرو برای جلوگیری از تحریف تاریخچه پس از تغییر تعرفه
    rate_in_micros_per_1k   BIGINT NOT NULL,
    rate_out_micros_per_1k  BIGINT NOT NULL,
    settled_cost_micros     BIGINT NULL,
    baseline_equiv_micros   BIGINT NOT NULL DEFAULT 0,
    active_flux_modules     TEXT[] NOT NULL DEFAULT '{}', -- {'build_pack','repomap','surgical_edit','artifact_cache'}
    ttft_ms                 INT NULL,                -- زمان تا اولین بخش مفید پاسخ (شرط SLA)
    total_latency_ms        INT NOT NULL,            -- کل زمان پاسخ از لحظه ثبت در پورتال
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (project_id, period_key) REFERENCES core_iam_finops.flux_project_budgets(project_id, period_key)
);

-- ۷. لاگ ممیزی امنیتی مدیریت حساب‌ها و مجوزها (بدون ثبت رمز عبور یا کلید)
CREATE TABLE core_iam_finops.security_audit_logs (
    log_id          BIGSERIAL PRIMARY KEY,
    actor_user_id   UUID NOT NULL REFERENCES core_iam_finops.users(user_id),
    target_user_id  UUID NULL,
    project_id      UUID NULL,
    action_type     VARCHAR(50) NOT NULL, -- 'USER_CREATE','TEMP_PASS_RESET','ROLE_CHANGE','ACCESS_REVOKE','BUDGET_CAP_UPDATE','PROVIDER_SWITCH'
    metadata_json   JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### ۵.۲. اسکیمای اختصاصی هر پروژه (`proj_XX`) — هم‌تراز با `.pbix`، نگاشت `M:N` و ذخیره‌سازی افزایشی

درون اسکیمای هر یک از ۱۰+ پروژه (مانند `proj_01`)، جداول زیر با کلیدهای خارجی کامل، تفکیک دقیق سطح فعالیت و سطح المان، جداول واسط نگاشت برای سؤال مرجع پذیرش، و ساختار محتوامحور (`Content-Addressed`) برای اسناد ایجاد می‌شوند:

```sql
CREATE SCHEMA IF NOT EXISTS proj_01;

-- ۱. جدول نسخه‌بندی اتمی پروژه، تاریخ برش و پارامتر پیش‌فرض تسعیر ارز
CREATE TABLE proj_01.data_versions (
    version_id              UUID PRIMARY KEY,
    version_number          INT UNIQUE NOT NULL,
    cutoff_date_miladi      DATE NOT NULL,
    cutoff_date_jalali      VARCHAR(10) NOT NULL,
    default_euro_rate_ktmn  NUMERIC(12,3) NOT NULL,
    adjustment_factor       NUMERIC(8,4) NOT NULL DEFAULT 1.0000,
    publish_state           VARCHAR(20) NOT NULL CHECK (
        publish_state IN ('STAGING', 'VALIDATED', 'PBIRS_REFRESHING', 'PUBLISHED', 'FAILED', 'ROLLED_BACK')
    ),
    validation_errors_json  JSONB NOT NULL DEFAULT '[]'::jsonb, -- فایل، شیت، ردیف، ستون
    published_by            UUID NOT NULL,
    published_at            TIMESTAMPTZ NULL
);

-- ۲. جدول تقویم مهندسی پروژه (منطبق بر DATES در PBIX با گروه‌بندی شنبه‌محور)
CREATE TABLE proj_01.dim_calendar (
    date_miladi          DATE PRIMARY KEY,
    date_jalali          VARCHAR(10) NOT NULL,
    week_saturday_date   DATE NOT NULL,
    week_saturday_jalali VARCHAR(10) NOT NULL,
    jalali_year_month    VARCHAR(7) NOT NULL
);

-- ۳. جدول المان‌های مدل BIM و استاندارد کدگذاری CATxx
CREATE TABLE proj_01.bim_elements (
    version_id          UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT '4D_PLANNING',
    discipline_group    VARCHAR(40) NOT NULL,            -- 'STR', 'WINDOW_WALL', 'HEAVY_SUBSTRUCTURE', 'MEP'
    revit_element_id    VARCHAR(64) NOT NULL,            -- elementId در PBIX
    speckle_object_id   VARCHAR(128) NULL,               -- Object IDs برای هایلایت در ویوئر سه‌بعدی داخلی
    model_info_ref      TEXT NULL,
    element_type_name   VARCHAR(200) NULL,
    cat01_system        VARCHAR(120) NULL,
    cat03_micro_loc     VARCHAR(150) NULL,
    cat04_work_package  VARCHAR(150) NULL,
    cat05_size          VARCHAR(100) NULL,
    cat06_unit          VARCHAR(40) NOT NULL,            -- کلید کنترل همگنی واحد در رسم نمودار
    cat09_design_qty    NUMERIC(18,4) NOT NULL DEFAULT 0,
    cat12_base_cost_rls NUMERIC(20,2) NOT NULL DEFAULT 0,
    cat13_name          VARCHAR(250) NULL,
    mapping_is_valid    BOOLEAN NOT NULL DEFAULT TRUE,
    PRIMARY KEY (version_id, revit_element_id)
);

-- ۴. جدول فعالیت‌های زمان‌بندی مستقیم MS Project (.mpp از طریق MPXJ)
CREATE TABLE proj_01.schedule_activities (
    version_id              UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain             VARCHAR(30) NOT NULL DEFAULT '4D_PLANNING',
    activity_uid            VARCHAR(64) NOT NULL,
    wbs_code                VARCHAR(120) NOT NULL,
    task_name               TEXT NOT NULL,
    system_category_fa      VARCHAR(120) NULL,
    calendar_name           VARCHAR(100) NULL,
    baseline_start          DATE NULL,
    baseline_finish         DATE NULL,
    planned_start           DATE NOT NULL,
    planned_finish          DATE NOT NULL,
    actual_start            DATE NULL,
    actual_finish           DATE NULL,
    weight_factor_pv        NUMERIC(10,6) NOT NULL DEFAULT 0,
    planned_pct_at_cutoff   NUMERIC(6,2) NOT NULL DEFAULT 0,
    actual_pct_at_cutoff    NUMERIC(6,2) NOT NULL DEFAULT 0,
    total_float_days        NUMERIC(8,2) NULL,
    is_critical_verified    BOOLEAN NOT NULL DEFAULT FALSE,
    predecessors_json       JSONB NOT NULL DEFAULT '[]'::jsonb,
    PRIMARY KEY (version_id, activity_uid)
);

-- ۵. جدول نگاشت چند-به-چند فعالیت‌های زمان‌بندی و المان‌های مدل (BIM 4D Link)
CREATE TABLE proj_01.bim_4d_links (
    version_id          UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT '4D_PLANNING',
    activity_uid        VARCHAR(64) NOT NULL,
    revit_element_id    VARCHAR(64) NOT NULL,
    allocation_ratio    NUMERIC(7,4) NOT NULL DEFAULT 1.0000 CHECK (allocation_ratio > 0 AND allocation_ratio <= 1),
    link_verified       BOOLEAN NOT NULL DEFAULT TRUE,
    PRIMARY KEY (version_id, activity_uid, revit_element_id),
    FOREIGN KEY (version_id, activity_uid) REFERENCES proj_01.schedule_activities(version_id, activity_uid),
    FOREIGN KEY (version_id, revit_element_id) REFERENCES proj_01.bim_elements(version_id, revit_element_id)
);

-- ۶-الف. سری زمانی وزن روزانه برنامه و عملکرد در سطح فعالیت (جلوگیری از دوبارشماری و خطای PK)
CREATE TABLE proj_01.task_daily_weights (
    version_id          UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT '4D_PLANNING',
    date_miladi         DATE NOT NULL REFERENCES proj_01.dim_calendar(date_miladi),
    activity_uid        VARCHAR(64) NOT NULL,
    daily_weight_pv     NUMERIC(12,8) NOT NULL DEFAULT 0,
    daily_weight_ev     NUMERIC(12,8) NOT NULL DEFAULT 0,
    PRIMARY KEY (version_id, date_miladi, activity_uid),
    FOREIGN KEY (version_id, activity_uid) REFERENCES proj_01.schedule_activities(version_id, activity_uid)
);

-- ۶-ب. سری زمانی جریان نقدینگی روزانه در سطح المان (منطبق بر ElementDailyCashFlow و CASH FLOW-STR)
CREATE TABLE proj_01.element_daily_cashflow (
    version_id              UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain             VARCHAR(30) NOT NULL DEFAULT '5D_COST',
    date_miladi             DATE NOT NULL REFERENCES proj_01.dim_calendar(date_miladi),
    revit_element_id        VARCHAR(64) NOT NULL,
    periodic_cashflow_mrls  NUMERIC(18,4) NOT NULL DEFAULT 0,
    PRIMARY KEY (version_id, date_miladi, revit_element_id),
    FOREIGN KEY (version_id, revit_element_id) REFERENCES proj_01.bim_elements(version_id, revit_element_id)
);

-- ۷. دفتر ۵ لایه احجام، هزینه و صورت‌وضعیت (BIM 5D)
CREATE TABLE proj_01.bim_5d_cost_ledger (
    version_id              UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain             VARCHAR(30) NOT NULL DEFAULT '5D_COST',
    boq_row_code            VARCHAR(80) NOT NULL,
    wbs_code                VARCHAR(120) NULL,
    cat04_work_package      VARCHAR(150) NULL,
    item_description_fa     TEXT NOT NULL,
    unit_name               VARCHAR(40) NOT NULL,
    qty_1_model_bim         NUMERIC(18,4) NOT NULL DEFAULT 0, -- ۱. مقدار مدل سه‌بعدی
    qty_2_contractual       NUMERIC(18,4) NOT NULL DEFAULT 0, -- ۲. مقدار قراردادی
    qty_3_site_recorded     NUMERIC(18,4) NOT NULL DEFAULT 0, -- ۳. مقدار اجرای ثبت‌شده کارگاه
    qty_4_consultant_appr   NUMERIC(18,4) NOT NULL DEFAULT 0, -- ۴. مقدار تأییدشده مشاور/کارفرما
    qty_5_paid_settled      NUMERIC(18,4) NOT NULL DEFAULT 0, -- ۵. مقدار پرداخت‌شده قطعی
    unit_rate_rls           NUMERIC(20,2) NOT NULL DEFAULT 0,
    approved_amount_mrls    NUMERIC(20,4) NOT NULL DEFAULT 0,
    paid_amount_mrls        NUMERIC(20,4) NOT NULL DEFAULT 0,
    payment_status_fa       VARCHAR(60) NOT NULL,
    source_file_sheet_row   VARCHAR(250) NOT NULL,
    PRIMARY KEY (version_id, boq_row_code)
);

-- ۸. جدول اقلام خرید و تدارکات (بدون کلید تک‌مقداری محدودکننده)
CREATE TABLE proj_01.procurement_items (
    version_id              UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain             VARCHAR(30) NOT NULL DEFAULT 'PROCUREMENT',
    procurement_item_id     VARCHAR(64) NOT NULL,
    item_title_fa           VARCHAR(250) NOT NULL,
    technical_spec_summary  TEXT NULL,
    unit_name               VARCHAR(40) NULL,
    required_qty            NUMERIC(18,4) NULL,
    delivered_qty           NUMERIC(18,4) NOT NULL DEFAULT 0,
    required_on_site_date   DATE NULL,
    is_overdue_at_cutoff    BOOLEAN NOT NULL DEFAULT FALSE,
    missing_pr_fields       TEXT[] NOT NULL DEFAULT '{}',
    source_reference        VARCHAR(250) NOT NULL,
    PRIMARY KEY (version_id, procurement_item_id)
);

-- ۹-الف. مخزن محتوامحور فایل‌ها و خروجی‌های OCR (نمایه‌سازی افزایشی بدون تکثیر چانک بین نسخه‌ها)
CREATE TABLE proj_01.document_blobs (
    doc_blob_id         UUID PRIMARY KEY,
    sha256_hash         CHAR(64) UNIQUE NOT NULL,
    file_size_bytes     BIGINT NOT NULL,
    page_count          INT NOT NULL DEFAULT 0,
    ocr_engine          VARCHAR(40) NULL,            -- 'NATIVE_PYMUPDF' یا 'PADDLEOCR_ONNX_CPU'
    ocr_avg_confidence  NUMERIC(5,2) NULL,
    unreadable_pages    INT[] NOT NULL DEFAULT '{}', -- شماره صفحات ناخوانای PDF اسکن‌شده
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE proj_01.document_chunks (
    chunk_id                UUID PRIMARY KEY,
    doc_blob_id             UUID NOT NULL REFERENCES proj_01.document_blobs(doc_blob_id) ON DELETE CASCADE,
    page_number             INT NOT NULL,
    clause_or_section_ref   VARCHAR(120) NULL,
    chunk_text_clean        TEXT NOT NULL,
    tsv_persian             TSVECTOR,
    embedding_vec           VECTOR(768) NULL
);

CREATE INDEX idx_proj01_chunks_fts ON proj_01.document_chunks USING GIN (tsv_persian);
CREATE INDEX idx_proj01_chunks_vec ON proj_01.document_chunks USING HNSW (embedding_vec vector_cosine_ops);

-- ۹-ب. نگاشت سبک اسناد در هر نسخه و کشف تعارض نسخه‌ها
CREATE TABLE proj_01.version_documents (
    version_doc_id        UUID PRIMARY KEY,
    version_id            UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    doc_blob_id           UUID NOT NULL REFERENCES proj_01.document_blobs(doc_blob_id),
    data_domain           VARCHAR(30) NOT NULL DEFAULT 'CONTRACTS_DOCS',
    doc_canonical_key     VARCHAR(160) NOT NULL,     -- کلید خانواده سند برای کشف ویرایش‌های متعارض
    file_name             VARCHAR(255) NOT NULL,
    doc_version_label     VARCHAR(50) NULL,
    letter_or_clause_no   VARCHAR(100) NULL,
    doc_date_jalali       VARCHAR(10) NULL,
    has_version_conflict  BOOLEAN NOT NULL DEFAULT FALSE,
    conflict_summary_fa   TEXT NULL,
    is_deleted_in_version BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (version_id, file_name)
);

-- ۱۰. جداول واسط صریح M:N برای زنجیره سؤال مرجع پذیرش (جلوگیری از Fan-out Join و خطای علیت)
CREATE TABLE proj_01.procurement_activity_links (
    version_id          UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT 'PROCUREMENT',
    procurement_item_id VARCHAR(64) NOT NULL,
    activity_uid        VARCHAR(64) NOT NULL,
    impact_note_fa      TEXT NULL,
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    mapping_source      VARCHAR(200) NOT NULL,
    PRIMARY KEY (version_id, procurement_item_id, activity_uid),
    FOREIGN KEY (version_id, procurement_item_id) REFERENCES proj_01.procurement_items(version_id, procurement_item_id),
    FOREIGN KEY (version_id, activity_uid) REFERENCES proj_01.schedule_activities(version_id, activity_uid)
);

CREATE TABLE proj_01.procurement_evidence_links (
    version_id          UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT 'PROCUREMENT',
    procurement_item_id VARCHAR(64) NOT NULL,
    version_doc_id      UUID NOT NULL REFERENCES proj_01.version_documents(version_doc_id),
    page_number         INT NOT NULL,
    clause_ref          VARCHAR(120) NULL,
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (version_id, procurement_item_id, version_doc_id),
    FOREIGN KEY (version_id, procurement_item_id) REFERENCES proj_01.procurement_items(version_id, procurement_item_id)
);

CREATE TABLE proj_01.activity_boq_links (
    version_id          UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT '5D_COST',
    activity_uid        VARCHAR(64) NOT NULL,
    boq_row_code        VARCHAR(80) NOT NULL,
    allocation_ratio    NUMERIC(7,4) NOT NULL DEFAULT 1.0000 CHECK (allocation_ratio > 0 AND allocation_ratio <= 1),
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    mapping_source      VARCHAR(200) NOT NULL,
    PRIMARY KEY (version_id, activity_uid, boq_row_code),
    FOREIGN KEY (version_id, activity_uid) REFERENCES proj_01.schedule_activities(version_id, activity_uid),
    FOREIGN KEY (version_id, boq_row_code) REFERENCES proj_01.bim_5d_cost_ledger(version_id, boq_row_code)
);

-- ۱۱. مخزن خروجی‌های ذخیره‌شده (نمودار، PNG، اکسل و پیش‌نویس‌ها با بازخوانی ۰-توکن)
CREATE TABLE proj_01.saved_artifacts (
    artifact_id             UUID PRIMARY KEY,
    version_id              UUID NOT NULL REFERENCES proj_01.data_versions(version_id),
    created_by              UUID NOT NULL,
    data_domain             VARCHAR(30) NOT NULL,
    artifact_type           VARCHAR(30) NOT NULL CHECK (
        artifact_type IN ('CHART_BUNDLE', 'EXCEL_EXPORT', 'PURCHASE_REQ_DRAFT', 'LETTER_DRAFT')
    ),
    title_fa                VARCHAR(250) NOT NULL,
    applied_filters_json    JSONB NOT NULL,
    source_citations_json   JSONB NOT NULL,
    echarts_spec_json       JSONB NULL,
    png_jailed_path         TEXT NULL,
    xlsx_jailed_path        TEXT NULL,
    editable_markdown_body  TEXT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ۱۲. تاریخچه گفتگوهای کاملاً ایزوله در اسکیمای پروژه
CREATE TABLE proj_01.chat_sessions (
    session_id  UUID PRIMARY KEY,
    user_id     UUID NOT NULL,
    title_fa    VARCHAR(200) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE proj_01.chat_messages (
    message_id              UUID PRIMARY KEY,
    session_id              UUID NOT NULL REFERENCES proj_01.chat_sessions(session_id) ON DELETE CASCADE,
    version_id              UUID NULL REFERENCES proj_01.data_versions(version_id),
    role                    VARCHAR(20) NOT NULL CHECK (role IN ('USER', 'ASSISTANT', 'SYSTEM')),
    content_structured_json JSONB NOT NULL, -- تفکیک عدد محاسبه‌شده / شاهد سندی / برداشت تحلیلی
    receipt_id              UUID NULL,
    artifact_ids            UUID[] NOT NULL DEFAULT '{}',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### ۵.۳. نمونه تابع معنایی مشترک برای انطباق ۱۰۰٪ با صفحه `CASH FLOW-STR`

این تابع با فیلتر دقیق دیسیپلین (`STR` به‌صورت پیش‌فرض)، بازه تاریخ و `CAT03`/`CAT04` روی جدول مجزای `element_daily_cashflow` اجرا می‌شود:

```sql
CREATE OR REPLACE FUNCTION proj_01.fn_cashflow_str_summary(
    p_version_id        UUID,
    p_euro_rate_ktmn    NUMERIC DEFAULT NULL,
    p_discipline_group  VARCHAR DEFAULT 'STR',
    p_start_date        DATE DEFAULT NULL,
    p_end_date          DATE DEFAULT NULL,
    p_cat03_micro_loc   VARCHAR DEFAULT NULL,
    p_cat04_work_pkg    VARCHAR DEFAULT NULL
)
RETURNS TABLE (
    week_saturday_miladi        DATE,
    week_saturday_jalali        VARCHAR,
    periodic_cashflow_adj_mrls  NUMERIC,
    cumulative_cashflow_adj_mrls NUMERIC,
    periodic_cost_dynamic_eur   NUMERIC
) LANGUAGE sql STABLE AS $$
    WITH params AS (
        SELECT
            v.version_id,
            v.adjustment_factor,
            COALESCE(p_euro_rate_ktmn, v.default_euro_rate_ktmn) AS euro_rate_ktmn
        FROM proj_01.data_versions v
        WHERE v.version_id = p_version_id
    ),
    weekly AS (
        SELECT
            c.week_saturday_date,
            c.week_saturday_jalali,
            ROUND(SUM(d.periodic_cashflow_mrls * p.adjustment_factor), 2) AS periodic_adj_mrls,
            -- هر ۱ میلیون ریال برابر ۱۰۰ هزار تومان است؛ با نرخ یورو به «هزار تومان»، تقسیم بر نرخ معادل ضرب در ضریب ۱۰۰ می‌شود:
            ROUND(SUM((d.periodic_cashflow_mrls * p.adjustment_factor * 100.0) / NULLIF(p.euro_rate_ktmn, 0)), 2) AS periodic_eur
        FROM proj_01.element_daily_cashflow d
        JOIN proj_01.bim_elements e
          ON e.version_id = d.version_id AND e.revit_element_id = d.revit_element_id
        JOIN proj_01.dim_calendar c
          ON c.date_miladi = d.date_miladi
        CROSS JOIN params p
        WHERE d.version_id = p.version_id
          AND (p_discipline_group IS NULL OR e.discipline_group = p_discipline_group)
          AND (p_start_date IS NULL OR d.date_miladi >= p_start_date)
          AND (p_end_date IS NULL OR d.date_miladi <= p_end_date)
          AND (p_cat03_micro_loc IS NULL OR e.cat03_micro_loc = p_cat03_micro_loc)
          AND (p_cat04_work_pkg IS NULL OR e.cat04_work_package = p_cat04_work_pkg)
        GROUP BY c.week_saturday_date, c.week_saturday_jalali
    )
    SELECT
        week_saturday_date,
        week_saturday_jalali,
        periodic_adj_mrls,
        SUM(periodic_adj_mrls) OVER (ORDER BY week_saturday_date),
        periodic_eur
    FROM weekly
    ORDER BY week_saturday_date;
$$;
```

### ۵.۴. الگوی سیاست `Row-Level Security` (`RLS`) برای قرنطینه حوزه‌های کاربری

برای تضمین مسدود بودن دسترسی نقش `Viewer` به حوزه‌های غیرمجاز در سطح موتور پایگاه داده (علاوه بر لایه `API`)، بک‌اند پیش از اجرای هر کوئری فقط‌خواندنی در تراکنش، متغیر نشست `app.allowed_domains` را مقداردهی می‌کند (`SET LOCAL`):

```sql
ALTER TABLE proj_01.bim_5d_cost_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE proj_01.procurement_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE proj_01.version_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE proj_01.saved_artifacts ENABLE ROW LEVEL SECURITY;

CREATE POLICY domain_isolation_cost ON proj_01.bim_5d_cost_ledger
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );

CREATE POLICY domain_isolation_proc ON proj_01.procurement_items
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );

CREATE POLICY domain_isolation_docs ON proj_01.version_documents
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );

CREATE POLICY domain_isolation_artifacts ON proj_01.saved_artifacts
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );
```

---

## ۶. معماری امنیت، قرنطینه نقش‌ها، `SSO` در `PBIRS` و مجوزهای مایکروسافت

جداسازی افقی (بین پروژه‌ها) و محدودیت عمودی (سطح دسترسی داده‌ای درون هر پروژه) به صورت اجباری در سمت سرور اعمال می‌شود.

### ۶.۱. ماتریس نقش‌ها و دسترسی‌های کاربران

| نقش کاربری | قلمرو دسترسی | فیچرهای کلیدی در اختیار | محدودیت‌های امنیتی (خط قرمزها) |
| :--- | :--- | :--- | :--- |
| **مدیر سامانه (`System Admin`)** | پنل مدیریت مرکزی (`core_iam_finops`) | ساخت حساب یکتا، صدور/بازنشانی رمز موقت، تعیین نقش و پروژه‌های مجاز، غیرفعال‌سازی فوری حساب، مدیریت سقف بودجه دوره‌ای توکن، مشاهده درصد کاهش مصرف `Flux`، تعویض تنظیمات `API` ایرانی و عملیات بکاپ/عیب‌یابی وب | عدم مشاهده رمزهای عبور یا کلید `API` پس از ثبت، عدم دسترسی فله‌ای به اسناد/چت‌های پروژه‌ها بدون مجوز صریح، و عدم امکان حذف لاگ‌های ممیزی |
| **اپراتور پروژه (`Operator`)** | پوشه ورودی و کنسول انتشار پروژه‌های مجاز | کپی-پیست فایل در ویندوز، مشاهده خطاهای اعتبارسنجی (شیت/ردیف/ستون و صفحات ناخوانای `OCR`)، انتشار نسخه سالم، بازگشت به نسخه قبلی (`Rollback`) و ویرایش مجاز ظاهر گزارش در `Power BI Desktop` سازگار | عدم دسترسی به تنظیمات امنیتی سامانه، حساب کاربران دیگر یا سقف بودجه پروژه‌ها |
| **مدیر پروژه (`Project Manager`)** | فضای تحلیلی پروژه‌های مجاز (کلیه حوزه‌ها) | مشاهده یکپارچه داشبورد `4D/5D` و چت‌بات با یک بار ورود، تغییر صریح بین پروژه‌های مجاز، دریافت جدول/نمودار/`Excel` و تهیه و ویرایش جراحی پیش‌نویس خرید و مکاتبات | عدم دسترسی به پروژه‌های غیرمجاز و عدم ارسال یا ثبت خودکار درخواست خرید یا نامه‌های حقوقی/اداری |
| **مشاهده‌کننده (`Viewer`)** | فضای تحلیلی پروژه (صرفاً حوزه‌های مجاز) | مشاهده گزارش و پرسش از دستیار صرفاً در چارچوب برچسب‌های مجاز خود (`4D_PLANNING`، `5D_COST`، `PROCUREMENT`، `CONTRACTS_DOCS`) | مسدود بودن دسترسی به جداول، اسناد و خروجی‌های خارج از حوزه مجاز هم در `Power BI` و هم در ابزارهای `SQL/RAG` چت‌بات |

### ۶.۲. چهار لایه دفاعی جداسازی، `SSO` در `PBIRS` و قطع آنی نشست

1. **درگاه یکپارچه `Edge Auth` در `Reverse Proxy` (`auth_request` / `forward_auth`) + افزونه `IAuthenticationExtension2`:**
   * ورود کاربر با نام کاربری و رمز اختصاصی روی `HTTPS` انجام می‌شود.
   * **قطع آنی نشست در لبه درگاه:** از آنجا که `PBIRS` ممکن است کوکی احراز هویت داخلی خود را در حافظه نگه دارد، **تمامی درخواست‌های ورودی به مسیرهای `PBIRS`، سرویس `Speckle` داخلی، دانلود فایل و `API` چت‌بات ابتدا در `Reverse Proxy` از اندپوینت داخلی `/internal/auth/verify` استعلام می‌شوند.** با غیرفعال شدن حساب یا افزایش `session_epoch` در `Redis`، حتی نشست بازِ درون `iframe` گزارش `Power BI` بلافاصله در درخواست بعدی مسدود می‌گردد.
   * ماژول سفارشی `IAuthenticationExtension2` در `PBIRS` صرفاً پس از تأیید امضای کوتاه‌مدت درگاه روی دامنه مشترک (`SameSite=Lax; Secure; HttpOnly`) هویت کاربر را به نشست گزارش متصل می‌کند.
2. **جداسازی واقعی گزارش‌ها در `PBIRS` و واقع‌بینی `RLS`:**
   * جداسازی بین ۱۰+ پروژه به‌جای یک گزارش مشترک، از طریق **پوشه و فایل `.pbix` مجزا برای هر پروژه در `PBIRS`** به همراه کنترل مسیر در `Reverse Proxy` اعمال می‌شود.
   * در حالت `Custom Authentication` در `PBIRS`، نگاشت خودکار گروه `Active Directory` به `RLS` پشتیبانی نمی‌شود؛ بنابراین محدودیت حوزه‌ای `Viewer` در گزارش از طریق **`Dynamic RLS` مبتنی بر `USERNAME()`** (یا انتشار نمای اختصاصی برای حوزه مجاز) اعمال می‌شود. نکته عملیاتی: در حالت `Import`، تغییر جدول نگاشت `RLS` در گزارش نیازمند `Refresh` مدل است، در حالی که روی لایه `PostgreSQL` و چت‌بات اعمال آن آنی است.
3. **تغییر صریح فضای کاری (`Explicit Workspace Switch`):** هر توکن نشست در `Redis` در هر لحظه تنها یک `active_project_id` دارد و تغییر پروژه نیازمند جابه‌جایی صریح در نوار بالایی پورتال با پاک‌سازی وضعیت نمایش و چت است.
4. **قرنطینه دیتابیس، `RAG` و حصار فایل‌سیستم (`resolve_jailed_path`):** اسکیمای مجزا + `RLS` در `PostgreSQL` + جست‌وجوی `RAG` مقید به `version_id` همان پروژه + زندان مسیر `Flux` برای جلوگیری از خروج عملیات فایل‌سیستم از پوشه پروژه.

### ۶.۳. شفاف‌سازی مجوزهای `Microsoft` (جهت تعیین تکلیف پیش از توافق)

استقرار قانونی `Power BI Report Server` در محیط داخلی نیازمند مجوز معتبر مایکروسافت است: در `SQL Server 2022` و قبل‌تر، حق اجرای `PBIRS` منوط به لایسنس **`SQL Server Enterprise Edition` دارای `Software Assurance` (`SA`)** (یا ظرفیت `Microsoft Fabric F64+`) است؛ در `SQL Server 2025` و جدیدتر، پوشش `Standard/Enterprise Core` با قواعد جدیدتر مایکروسافت مطرح است. نویسندگان و اصلاح‌کنندگان `.pbix` نیازمند لایسنس `Power BI Pro` هستند، اما کاربران مشاهده‌کننده در مدل سرور داخلی نیازی به لایسنس جداگانه `Pro` ندارند. مسئولیت تأمین و وضعیت مجوز فعلی کارفرما در مرحله `PoC` پیش از قرارداد نهایی می‌شود.

---

## ۷. چرخه ورود داده، قرارداد نگاشت، `OCR` فارسی و `RAG` هیبریدی

### ۷.۱. جدول تفکیک سطح پشتیبانی قالب‌های فایل

| قالب ورودی | ذخیره نسخه‌دار | خوانش مستقیم ساختاریافته | تحلیل عددی / متنی در چت | انتشار در `Power BI` | کنترل‌های تخصصی |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`MS Project` (`.mpp`)** | بله | بله (مستقیم با `MPXJ`) | بله (`4D` و مسیر بحرانی) | بله | ورود مستقیم `.mpp` واقعی؛ حفظ و آزمون شناسه فعالیت، `WBS`، روابط، تقویم و خط مبنا (`Baseline`) |
| **`Excel / CSV`** | بله | بله | بله (`5D` و تدارکات) | بله | گزارش خطای دقیق با نام فایل، نام شیت، شماره ردیف و ستون |
| **خروجی `Power Query`** | بله | بله | بله | بله | استفاده از خروجی معتبر تثبیت‌شده (بدون اجرای کد ناشناس یا ارسال رشته اتصال و اسرار به مدل) |
| **`PDF` متنی** | بله | استخراج متن و ساختار | بله (`RAG` محلی) | متادیتای اسناد | بازیابی دقیق نام و نسخه سند، شماره صفحه و شماره بند یا نامه؛ تشخیص تعارض نسخه‌ها |
| **`PDF` اسکن‌شده** | بله | موتور `OCR` فارسی روی `CPU` | بله (`RAG` محلی) | شاخص خوانایی | سنجش اطمینان `OCR` به ازای هر صفحه و اعلام صریح لیست شماره **«صفحات ناخوانا»** به اپراتور |
| **`PBIX` و نگاشت `BIM`** | بله | حفظ `DAX` و کلیدهای `CATxx` | بله (عناصر مدل `4D/5D`) | بله (`Speckle` داخلی) | حذف توکن‌های هاردکدشده `bim2bi.ir` و بررسی عملی `Refresh` و ویژوال سه‌بعدی روی سرور مقصد |

### ۷.۲. مکانیزم انتشار اتمی و بازگشت نسخه

1. **تشخیص پایان کپی و حذف پردازش تکراری:** رصدگر پوشه (`SMB Polling`) تا پایدار شدن اندازه فایل و آزاد شدن قفل ویندوز صبر می‌کند. سپس با بررسی هش محتوا (`sha256_hash` در `SourceIndex` و جدول `document_blobs`)، فایل‌های بدون تغییر دوباره پردازش یا `OCR` نمی‌شوند.
2. **قرنطینه خطا پیش از انتشار:** اگر فایلی ناقص یا معیوب باشد یا فایل‌های وابسته کسری داشته باشند، فرآیند در وضعیت `STAGING` متوقف شده و نسخه سالم فعال دست‌نخورده باقی می‌ماند.
3. **هم‌ترازی گزارش و چت:** انتشار نسخه جدید منوط به موفقیت کامل `Refresh` در `Power BI Report Server` است. در صورت شکست `Refresh`، وضعیت به `FAILED` رفته، انتشار موفق اعلام نمی‌شود و اپراتور یا مدیر در هر لحظه می‌تواند با دکمه `Rollback` اشاره‌گر `active_version_id` را به آخرین نسخه سالم برگرداند.

### ۷.۳. قرارداد استاندارد ورود داده و نگاشت متقاطع (`Canonical Mapping Contract`)

برای پاسخ‌گویی قطعی به زنجیره سؤال مرجع پذیرش بدون دوبارشماری یا حدس علیت، ساختار پوشه ورودی هر پروژه (`Inbox`) دارای قرارداد استاندارد زیر است:

1. **فایل زمان‌بندی (`.mpp`):** دارای شناسه یکتای فعالیت (`Unique ID` -> `activity_uid`)، کد `WBS`، روابط پیش‌نیازی، تقویم و خط مبنا.
2. **فایل احجام و صورت‌وضعیت `5D` (`cost_5d.xlsx`):** دارای شیت‌های استاندارد با ستون‌های اجباری `boq_row_code`، `item_description_fa`، `unit_name`، مقادیر پنج‌گانه (`qty_1_model_bim` تا `qty_5_paid_settled`)، `unit_rate_rls`، `payment_status_fa` و پارامترهای تاریخ برش و نرخ یورو در شیت `Metadata`.
3. **فایل تدارکات (`procurement.xlsx`):** دارای `procurement_item_id`، `item_title_fa`، `unit_name`، `required_qty`، `delivered_qty`، `required_on_site_date` و کد مرجع سند مرتبط.
4. **جدول نگاشت متقاطع (`mapping_crosswalk.xlsx`):** دارای شیت‌های مجزا برای پیوندهای تاییدشده `activity_uid <-> revit_element_id`، `activity_uid <-> boq_row_code` (با `allocation_ratio`)، `procurement_item_id <-> activity_uid` و `procurement_item_id <-> doc_canonical_key / page_number`. هر پیوند غایب در این جدول یا بدون شاهد سندی، در پاسخ دستیار صریحاً **`تأیید نشده`** اعلام می‌شود.

### ۷.۴. پشته بومی `OCR` فارسی و `RAG` هیبریدی روی `CPU`

* **استخراج دولایه `PDF`:** ابتدا متن بومی با `PyMuPDF` (`fitz`) استخراج می‌شود؛ تنها صفحاتی که فاقد لایه متن معتبر باشند به صف `OCR` ارسال می‌گردند تا مصرف `CPU` به حداقل برسد. موتور `OCR` از **`PaddleOCR` (`ONNX Runtime CPU`)** با مدل شناسایی خط عربی/فارسی و پس‌پردازش نرمال‌سازی نویسه‌ها استفاده می‌کند. هر صفحه با میانگین اطمینان کمتر از آستانه مصوب (پیش‌فرض `0.65`) در ستون `unreadable_pages` ثبت و به اپراتور گزارش می‌شود.
* **بازیابی هیبریدی فارسی روی `CPU`:** برای رفع ضعف جست‌وجوی صرفاً واژگانی در مترادف‌های مهندسی فارسی و پرهیز از هزینه سنگین مدل‌های `GPU`:
  1. **نرمال‌سازی قطعی فارسی:** یکسان‌سازی `ی/ک`، حذف اعراب، استانداردسازی نیم‌فاصله (`ZWNJ`) و حذف ایست‌واژه‌ها پیش از ایندکس `PostgreSQL FTS` (`GIN`).
  2. **بردارسازی آفلاین `INT8` روی `CPU`:** استخراج بردارهای ۷۶۸بعدی (`VECTOR(768)`) با یک مدل چندزبانه کوانتیزه‌شده سبک (`ONNX INT8`، بدون نیاز به اینترنت و ذخیره‌شده در بسته آفلاین).
  3. **رتبه‌بندی ترکیبی (`RRF` + `Flux build_pack`):** ترکیب نتایج `FTS` و `pgvector` (`HNSW`) با الگوریتم `Reciprocal Rank Fusion` (`RRF`)، حذف اسناد منسوخ و بسته‌بندی حریصانه شواهد با `build_pack` پیش از ارسال به `LLM`.

---

## ۸. معماری دستیار هوشمند و موتور رسم نمودار ۱۰۰٪ دقیق

### ۸.۱. ساختار پاسخ‌گویی مستند و پوشش کارکردهای روزمره مهندسی

پاسخ‌های دستیار در نمای یک‌سوم صفحه به سه بخش بصری مجزا تفکیک می‌شوند: **۱) عدد محاسبه‌شده** (از کوئری‌های فقط‌خواندنی روی داده نسخه‌دار)، **۲) متن و شاهد سندی** (با ذکر نام سند، نسخه، صفحه و شماره بند/نامه) و **۳) برداشت تحلیلی یا پیش‌نویس قابل ویرایش**. حوزه‌های عملیاتی تحت پوشش عبارت‌اند از:

* **کنترل پروژه و `BIM 4D`:** مقایسه برنامه و عملکرد در تاریخ برش، فهرست فعالیت‌های عقب‌افتاده و عناصر مدل `BIM` مرتبط (`revit_element_id` / `CAT04`)، و تحلیل اثر بر مسیر بحرانی (صرفاً در صورت وجود داده و منطق کافی در جدول `schedule_activities`).
* **احجام، هزینه و صورت‌وضعیت در `BIM 5D`:** تفکیک دقیق ۵ لایه از جدول `bim_5d_cost_ledger` شامل مقدار مدل، مقدار قراردادی، اجرای ثبت‌شده، مقدار تأییدشده و وضعیت پرداخت همراه با واحد، تاریخ برش، نرخ تسعیر یورو و ردیف مرجع.
* **خرید و تدارکات:** شناسایی اقلام معوق در جدول `procurement_items`، اثبات ارتباط مستند با فعالیت‌های پروژه از طریق جداول واسط `procurement_activity_links` و `procurement_evidence_links` و تولید **پیش‌نویس قابل ویرایش درخواست خرید** با درج مبنا و فهرست اطلاعات ناقص (`missing_pr_fields`) بدون ثبت یا ارسال خودکار.
* **قرارداد، صورت‌جلسه و مکاتبات:** بازیابی بندها و نامه‌ها، اعلام صریح **تعارض نسخه‌ها (`has_version_conflict`)** و تولید پیش‌نویس قابل ویرایش مکاتبات جهت تأیید انسانی (بدون اعلام نظر حقوقی قطعی یا ارسال خودکار).
* **منطق سخت‌گیرانه سؤال مرجع پذیرش:** در تحلیل زنجیره «فعالیت عقب‌افتاده $\leftarrow$ قلم خرید تحویل‌نشده $\leftarrow$ حجم اجرا/تأییدشده $\leftarrow$ شاهد سندی»، هم‌زمانی رویدادها یا شباهت عنوان‌ها هرگز دلیل رابطه علت و معلولی تلقی نمی‌شود و هر حلقه فاقد نگاشت تاییدشده یا مدرک صریحاً با عبارت **«تأیید نشده»** گزارش می‌گردد.

### ۸.۲. معماری تولید نمودار، جدول و اکسل بدون دخالت مدل در اعداد

برای تضمین دقت ۱۰۰ درصدی و برابری کامل با `Power BI`، مدل زبانی هرگز اعداد را تولید یا تایپ نمی‌کند و صرفاً پارامترهای ساختاری نمودار را از طریق `Tool Call` مشخص می‌سازد:

```text
[پرسش کاربر] ──▶ [LLM Tool Call: انتخاب قالب نمودار، نام View استاندارد، فیلتر و نرخ یورو]
                        │
                        ▼
    [اجرای مستقیم کوئری فقط‌خواندنی روی Semantic Views مشترک با Power BI در PostgreSQL]
                        │
                        ▼
    [نگهبان مهندسی داده (Unit Guard): بررسی ستون cat06_unit / unit_name و جلوگیری از جمع واحدهای ناهمگن]
                        │
                        ▼
    [موتور رندر سمت سرور روی CPU: Apache ECharts (SSR SVG) + Sharp (RTL/Vazirmatn) + OpenPyXL]
      ├── ۱. نمودار تعاملی در پنل چت + سوئیچ جدول داده + بزرگ‌نمایی تمام‌صفحه (Modal)
      ├── ۲. فایل تصویر PNG باکیفیت با واترمارک نسخه داده، تاریخ برش، نرخ یورو، فیلتر و منبع
      └── ۳. فایل Excel شامل شیت داده معتبر، نمودار بومی اکسل و شیت شناسنامه مرجع
                        │
                        ▼
    [ذخیره دائمی در جدول saved_artifacts ──▶ نمایش مجدد و دانلود بعدی = ۰ فراخوانی API]
```

---

## ۹. موتور بهینه‌سازی مصرف توکن، مسیریابی `SLA` و ممیزی `FinOps` مبتنی بر `Flux v0.7.0`

هسته مدیریت توکن، بسته‌بندی شواهد و حسابداری بودجه سامانه مستقیماً بر روی ماژول‌های منتخب نسخه **`0.7.0`** مخزن متن‌باز **`Flux`** (`Apache-2.0` / `Python 3.12`) بنا شده است (و فایل `ThirdPartyNotices.txt` آن در پیوست مجوزهای تحویلی لحاظ می‌گردد).

### ۹.۱. جدول نگاشت ماژول‌های `Flux v0.7.0` در معماری پورتال `BIM`

| ماژول در مخزن `Flux v0.7.0` | تصمیم معماری | کارکرد دقیق در کاهش مصرف توکن، امنیت و حفظ `SLA` |
| :--- | :--- | :--- |
| **`knowledge/retrieval.py` (`build_pack`) + `tokenizer-cache/`** | **استفاده مستقیم + کالیبراسیون** | بسته‌بندی حریصانه و بودجه‌محور شواهد اسناد با **صفر فراخوانی مدل** (`model_calls: 0`)، حذف اسناد منسوخ، نرمال‌سازی فارسی، اعمال مجوز پروژه پیش از رتبه‌بندی و شمارش آفلاین توکن با کش محلی `tiktoken` (`o200k_base`) همراه با ضریب کالیبراسیون ارائه‌دهنده |
| **`agentic/repomap.py`** (گراف وابستگی و `PageRank`) | **بومی‌سازی روی گراف `BIM`** | ساخت نقشه متنی فشرده از ارتباط فعالیت‌های `.mpp`، کدهای `CAT04`، ردیف‌های `5D`، اقلام خرید و شماره‌نامه‌ها به‌جای ارسال جداول خام بزرگ به پرامپت |
| **`agentic/surgical.py` (`<flux-edit>`)** | **استفاده مستقیم برای پیش‌نویس‌ها** | اصلاح نقطه‌ای پیش‌نویس «درخواست خرید» و «نامه‌های اداری» با بلوک‌های `SEARCH/REPLACE` در نوبت‌های ویرایش، بدون بازنویسی کل سند در خروجی `LLM` |
| **`knowledge/sources.py` + `workspace.py`** (`SourceIndex` & `clean_text`) | **استفاده مستقیم** | نمایه‌سازی افزایشی بر پایه `sha256_hash`، رد خودکار فایل‌های حاوی کلید/اسرار و فیلتر `Regex` ضدنشت اطلاعات حساس پیش از ارسال به `API` |
| **`agentic/plan_act.py` + `sentinel.py`** | **استفاده مستقیم** | تضمین اجرای فقط‌خواندنی پیش از تایید انسانی پیش‌نویس‌ها (`Plan/Act`) و فشرده‌سازی قوانین ثابت هر پروژه با `ContextSentinel` برای جلوگیری از فراموشی قوانین در چت‌های طولانی |
| **`core/context.py` (`admit_context`) + مسیریاب قطعی پیش از فراخوانی** | **جایگزینی ارتقای دوپله‌ای کور با مسیریاب هوشمند** | دروازه کنترل بودجه ورودی پیش از ارسال؛ **مسیریاب قطعی سبک** (`Intent Router`) سؤالات ساده را مستقیم به مدل سریع/اقتصادی و سؤالات ترکیبی/مرجع را **مستقیم در گام اول** به مدل اصلی دقیق هدایت می‌کند تا تأخیر دو فراخوانی متوالی، زمان پاسخ (`SLA`) را نقض نکند |
| **`core/budget.py` + `core/service.py`** (`SharedBudget` & `Reconcile`) | **پیاده‌سازی در `PostgreSQL`** | دفتر کل بودجه دوره‌ای در `flux_project_budgets` بر پایه واحد صحیح (`micros`)، رزرو اتمی پیش از فراخوانی، ثبت `Snapshot` تعرفه، کف رزرو بازبینی و مدیریت صریح فراخوانی‌های قطع‌شده شبکه (`HELD_UNKNOWN` / `Reconcile`) |
| **`laya_decision.py` (بخش `CUDA`) و `web_session.py` / `google_tools.py`** | **حذف / جایگزینی با منطق `CPU`** | حذف کامل ابزارهای کوکی مرورگر و سرویس‌های گوگل برای رعایت امنیت و جایگزینی منطق وابسته به `GPU` با قوانین قطعی و `ONNX` روی `CPU` |

### ۹.۲. فرمول‌های علمی، کالیبراسیون توکنایزر و ممیزی مصرف

مطابق الزامات ممیزی کارفرما، سیستم هرگز توکن شمارش‌شده محلی (`tiktoken`) را به‌عنوان مصرف قطعی جا نمی‌زند و فراخوانی‌های قطع‌شده شبکه با مصرف نامعلوم (`HELD_UNKNOWN`) را «صفر» فرض نمی‌کند. به علاوه، از آنجا که ارائه‌دهندگان ایرانی ممکن است مدل‌هایی غیر از خانواده `OpenAI` (`Qwen`، `DeepSeek`، `Claude` یا `Gemini`) ارائه دهند، شمارش‌های محلی در فیلدهای `raw_baseline_in_local` با برچسب صریح **«برآورد هم‌مقیاس با کالیبراسیون مدل»** ثبت و در مقایسه هزینه مالی، اعداد رسمی رسید `API` (`provider_input_tokens` / `provider_output_tokens`) مبنای محاسبه قرار می‌گیرند:

1. **درصد فشرده‌سازی ورودی الگوریتمی:**
   $$
   \text{Input Token Reduction (\%)} = \left( 1 - \frac{\sum_{i \in S_{\text{settled}}} T_{\text{in, flux\_local}}^{(i)}}{\sum_{i \in S_{\text{settled}}} T_{\text{in, raw\_local}}^{(i)}} \right) \times 100
   $$

2. **درصد کاهش کل مصرف توکن (شامل بازخوانی ۰-توکن `Artifact Store`):**
   $$
   \text{Total Token Savings (\%)} = \left( 1 - \frac{\sum_{i \in S_{\text{settled}}} \left(T_{\text{in, api}}^{(i)} + T_{\text{out, api}}^{(i)}\right)}{\sum_{i \in S_{\text{settled}}} T_{\text{baseline\_equiv}}^{(i)} + \sum_{j \in S_{\text{artifact\_open}}} T_{\text{saved\_artifact}}^{(j)}} \right) \times 100
   $$

3. **درصد صرفه‌جویی خالص هزینه مالی (بر پایه `Snapshot` تعرفه در واحد `micros`):**
   $$
   \text{Net Cost Savings (\%)} = \left( 1 - \frac{\sum_{i \in S_{\text{settled}}} C_{\text{settled\_micros}}^{(i)}}{\sum_{i \in S_{\text{settled}} \cup S_{\text{artifact\_open}}} C_{\text{baseline\_micros}}^{(i)}} \right) \times 100
   $$

### ۹.۳. طراحی پنل مدیریت مصرف، بودجه و بازدهی `Flux` (`FinOps Panel`)

```text
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ پنل مدیریت مصرف، بودجه و بازدهی Flux v0.7 | پروژه: برج اداری الف ▼ | دوره: ۱۴۰۵-۰۹       │
├──────────────────────────┬────────────────────────────┬────────────────────────────────────┤
│ مصرف ثبت‌شده API ایرانی  │ درصد کاهش مصرف و برآورد    │ وضعیت سقف بودجه مستقل پروژه        │
│ ورودی: ۱۱۲,۴۰۰ | خروجی: ۳۵,۸۰۰ │ کاهش برآوردی ورودی: ثبت‌شده │ مصرف قطعی: ۷۴۱,۰۰۰ ریال            │
│ [برچسب: قطعی - رسید API] │ [خط مبنا: tiktoken کالیبره‌شده]│ رزرو نامعلوم شبکه (Hold): ۰ ریال   │
│ بازخوانی کش خروجی: ۶۴ بار (۰)│ صرفه‌جویی مالی: محاسبه‌شده  │ مانده از سقف ۵,۰۰۰,۰۰۰: ۸۵.۲٪      │
├──────────────────────────┴────────────────────────────┴────────────────────────────────────┤
│ تفکیک نوع فراخوانی‌ها: چت تحلیلی (۱۸۴) | نمایه‌سازی پولی (۰) | فراخوانی اصلاحی (۹)          │
│                                              [تنظیم سقف پروژه] [خروجی کامل Excel / CSV]   │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

### ۹.۴. چارچوب مرجع سقف توکن و زمان پاسخ (`SLA`) جهت تثبیت در پیوست آزمون

اعداد نهایی جدول زیر پس از اجرای بنچمارک مرحله `PoC` (بخش ۱۳.۱) روی `API` منتخب کارفرما و آرشیو نماینده، در پیوست قرارداد قفل می‌شوند:

| دسته پرسش (درخواست تازه بدون کش پاسخ) | حداکثر تعداد فراخوانی `API` | سقف توکن ورودی + خروجی | سقف زمان تا اولین بخش مفید (`TTFT`) | سقف زمان تا تکمیل کل پاسخ و خروجی |
| :--- | :---: | :---: | :---: | :---: |
| **۱. عددی صرف (`4D/5D` و نمودار از `SQL`)** | ۱ فراخوانی (`Tool Call` + خلاصه) | قابل قفل پس از `PoC` (هدف: $\le 2,500$) | هدف: $\le 3$ ثانیه | هدف: $\le 8$ ثانیه (شامل رندر نمودار) |
| **۲. سندی صرف (`RAG` و استناد بند/نامه)** | ۱ فراخوانی | قابل قفل پس از `PoC` (هدف: $\le 4,500$) | هدف: $\le 4$ ثانیه | هدف: $\le 12$ ثانیه |
| **۳. ترکیبی و سؤال مرجع پذیرش** | ۱ تا حداکثر ۲ فراخوانی | قابل قفل پس از `PoC` (هدف: $\le 7,500$) | هدف: $\le 5$ ثانیه | هدف: $\le 18$ ثانیه |
| **۴. ویرایش جراحی پیش‌نویس (`<flux-edit>`)** | ۱ فراخوانی | متناسب با اندازه پچ (بدون بازنویسی کامل) | هدف: $\le 3$ ثانیه | هدف: $\le 10$ ثانیه |

---

## ۱۰. توسعه روی `macOS` و چرخه شفاف نصب، ارتقا، بکاپ و حذف در ویندوز

به جای ساخت ابزارهای دسکتاپ سفارشی پرهزینه و دارای ریسک نگهداری (نصاب‌های اجرایی سنگین یا پوسته‌های دسکتاپ مجزا)، کل تحویل استقرار بر پایه **ابزارهای استاندارد، شفاف، قابل ممیزی و بومی ویندوز و داکر** طراحی شده است:

### ۱۰.۱. ساختار بسته تحویل آفلاین (`BIM-Portal-Release-v1.0.0.iso` / `.zip`)

```text
💿 بسته تحویل آفلاین (BIM-Portal-Release-v1.0.0.iso + SHA256SUMS)
├── compose/                     # فایل‌های شفاف و نسخه‌دار docker-compose.prod.yml + .env.example
├── payload/                     # ایمیج‌های آفلاین داکر (linux/amd64 .tar.zst) + کش آفلاین ONNX/tiktoken + افزونه SSO + قالب PBIX پاک‌سازی‌شده
├── scripts/                     # اسکریپت‌های شفاف و قابل ممیزی PowerShell:
│   ├── preflight.ps1            # بررسی پیش‌نیازها (CPU/RAM/Disk/VT-x/Ports/PBIRS/License)
│   ├── install.ps1              # تولید تصادفی کلیدهای محلی روی سرور کارفرما، بارگذاری ایمیج‌ها و راه‌اندازی
│   ├── upgrade.ps1              # آپدیت نسخه‌دار با اخذ اسنپ‌شات و تست سلامت؛ همراه با rollback.ps1
│   ├── backup.ps1 / restore.ps1 # بکاپ یک‌دست از PostgreSQL، تنظیمات و فایل‌های پروژه و بازیابی کامل در محیط تست
│   ├── collect-diagnostics.ps1  # جمع‌آوری لاگ خطا با سانسور خودکار اسرار و محتوای اسناد ([REDACTED])
│   └── uninstall.ps1            # حذف نرم‌افزار در دو حالت: ۱) حفظ کامل داده‌ها (پیش‌فرض ایمن)، ۲) امحای کامل با تایپ DELETE
├── source/                      # سورس‌کد کامل پورتال، بک‌اند، Flux، افزونه SSO و اسکریپت‌های بیلد
└── docs/                        # مجموعه کامل ۷ سند راهنمای تصویری نصب، بهره‌برداری و بازیابی
```

### ۱۰.۲. خط تولید خودکار روی `macOS` و مدیریت وب درون پورتال

1. **توسعه روی `macOS`:** کدنویسی پورتال و موتور `Flux` در `Docker Desktop` مک با `MOCK_PBI_MODE=true` (شبیه‌ساز قاب دو-سوم صفحه) انجام می‌شود و قالب `.pbix` در نسخه هماهنگ `Power BI Desktop (Optimized for Report Server)` روی ماشین مجازی ویندوز آماده می‌گردد.
2. **بیلد آفلاین `linux/amd64`:** تمامی ایمیج‌های داکر با دستور `docker buildx build --platform linux/amd64` همراه با کش آفلاین مدل‌های `PaddleOCR`، `ONNX INT8` و `tiktoken` ساخته شده و با `SHA256SUMS` امضا می‌شوند.
3. **تب راهبری و عیب‌یابی وب در پنل مدیر سامانه:** به‌جای اپلیکیشن دسکتاپ جداگانه، مدیر مجاز از طریق تب عملیات در خود پنل وب پورتال وضعیت زنده کانتینرها، سرویس `PBIRS`، مصرف دیسک ۱۰ پروژه، دکمه تهیه بکاپ و دکمه دانلود بسته عیب‌یابی سانسورشده (`[REDACTED]`) را در اختیار دارد.

### ۱۰.۳. استراتژی تست کامل پیش از تحویل (`Staging` آفلاین)

پیش از تحویل هر نسخه به کارفرما، بسته آفلاین روی یک **محیط تست ایزوله (`Windows Server 2022` + `Linux Docker`) بدون دسترسی به اینترنت** مستقر شده و با **اسکریپت مولد داده مصنوعی ۵۰ گیگابایتی (`Synthetic 10-Project BIM Dataset`)** تمامی سناریوها شامل ۱۰ فضای مستقل، فایل‌های `.mpp` و اکسل معیوب، اسناد هم‌نام و متعارض، زنجیره سؤال مرجع پذیرش، اتصال و قطع ناگهانی `API` ایرانی، ارتقا، بازگشت نسخه و بازیابی بکاپ آزموده می‌شوند.

---

## ۱۱. چارچوب آزمون‌های پذیرش نهایی (`Acceptance Test Plan`)

آزادسازی ۷۰ درصد مبلغ کل قرارداد منوط به قبولی کامل محصول نهایی در هر **۶ دسته آزمون عملیاتی** روی محیط مقصد کارفرما و ثبت شواهد در صورت‌جلسه تحویل است:

1. **فعال بودن و جداسازی حداقل ده فضا (`AC1`):** بررسی استقلال کامل حساب، پوشه، اسکیمای دیتابیس، گزارش و دستیار در هر ۱۰ فضا؛ تست رد شدن لینک مستقیم دانلود، مدل سه‌بعدی و جست‌وجو با کاربر نامجاز و تست عدم تداخل اسناد هم‌نام در پروژه‌های مختلف.
2. **کاربری ویندوز، ظرفیت ۵۰ گیگابایت و بازگشت نسخه (`AC2`):** سنجش ظرفیت تا ۵ گیگابایت در هر پروژه در مقیاس ۱۰ فضا با آرشیو نماینده؛ انتشار فایل سالم توسط اپراتور بدون کمک مجری؛ اثبات عدم تخریب نسخه معتبر در برابر فایل ناقص، معیوب یا شکست `Refresh` و اجرای موفق بازگشت نسخه.
3. **گزارش واقعی و کیفیت تحلیل مهندسی (`AC3`):** تأیید ورود یکباره (`SSO`)، `Refresh`، عملکرد ویژوال سه‌بعدی `BIM` در مرورگر واقعی (متصل به سرور داخلی بدون نشت به `bim2bi.ir`)، برابری کامل عدد گزارش و چت (در تقویم شنبه‌محور و نرخ یوروی یکسان)، صحت نمودار و خروجی `Excel`، دقت ارجاع سند، پیش‌نویس خرید/مکاتبه، پاسخ دقیق به سؤال مرجع پذیرش و تشخیص نگاشت نامعتبر و سند متعارض.
4. **ارائه‌دهنده ایرانی، محرمانگی، سرعت و سقف توکن (`AC4`):** بررسی اتصال واقعی به `API` رسمی منتخب کارفرما، محدود بودن داده ارسالی، نمایه‌سازی افزایشی (عدم پردازش مجدد اسناد ثابت هنگام رشد آرشیو)، رعایت همزمان سقف توکن و سقف زمان پاسخ (`SLA` روی درخواست‌های تازه بدون اتکا به کش پاسخ)، صفر بودن فراخوانی `API` در بازخوانی خروجی‌های ذخیره‌شده و حفظ پایداری داده و خروجی هنگام قطع دستی `API` و تعویض تنظیمات اتصال.
5. **مدیریت حساب، گزارش مصرف و درصد کاهش توکن (`AC5`):** ساخت حساب دو پروژه از پنل توسط مدیر کارفرما، بازنشانی رمز موقت، غیرفعال‌سازی حساب و قطع فوری نشست فعال (شامل `iframe` گزارش)؛ بررسی صحت انتساب توکن، هزینه، تفکیک تراکنش‌های قطعی/نامعلوم و محاسبه درصد کاهش مصرف توکن در دو پروژه؛ اثبات اینکه رسیدن یک پروژه به سقف مصرف، دسترسی یا مصرف پروژه دیگر را مختل نمی‌کند.
6. **استقلال کامل عملیات (`AC6` - نصب، حذف و بازیابی با مستندات):** راه‌اندازی سرویس و بازیابی کامل فایل پشتیبان در محیط آزمایشی توسط تیم کارفرما صرفاً با بسته‌های آفلاین، اسکریپت‌های شفاف و مستندات تحویلی، بدون دخالت مجری یا دسترسی او به محیط محفوظ.

---

## ۱۲. فهرست اقلام قابل تحویل، مستندات هفت‌گانه و کنترل هزینه مالکیت (`TCO`)

### ۱۲.۱. بسته تحویل نهایی به کارفرما

1. **بسته نصاب آفلاین (`BIM-Portal-Release-v1.0.0.iso` / `.zip`):** حاوی فایل‌های نسخه‌دار `Docker Compose`، اسکریپت‌های شفاف و مستند `PowerShell`، ایمیج‌های آفلاین کانتینرها (شامل سرور داخلی `Speckle` و کش آفلاین `ONNX`/`tiktoken`) و فایل‌های `SHA256SUMS`.
2. **سورس‌کد کامل سفارشی به همراه حق مالکیت بهره‌برداری:** شامل سورس پورتال، بک‌اند، ماژول‌های یکپارچه‌شده `Flux v0.7.0`، اسکریپت‌های پایگاه داده `PostgreSQL`، افزونه `SSO`، اسکریپت‌های استقرار و بیلد مجدد از سورس، همراه با حق قانونی راهبری، تغییر و سپردن تعمیر به شخص ثالث.
3. **فایل‌های پیکربندی و گزارش بازنگری‌شده:** نمونه تنظیمات بدون رمز (`.env.example`) و قالب `.pbix` پاک‌سازی‌شده (فاقد توکن خام و `bim2bi.ir` و سازگار با `Report Server`).
4. **مجموعه ۷ سند استاندارد عملیاتی و مدیریتی (`Runbooks`):**
   * **سند ۱ — معماری، استقرار و ساخت از سورس**
   * **سند ۲ — پیوست آزمون پذیرش و `SLA` (زمان پاسخ، ظرفیت و سقف توکن)**
   * **سند ۳ — راهنمای تصویری اپراتور پروژه (ویژه افراد غیرمتخصص)**
   * **سند ۴ — راهنمای راهبری مدیر سامانه و پنل `FinOps` / `Flux`**
   * **سند ۵ — کتابچه عملیاتی بکاپ، بازیابی بحران (`DR`) و آپدیت/حذف**
   * **سند ۶ — فهرست وابستگی‌ها و مجوزها (`SBOM & Licenses` شامل `Apache-2.0`)**
   * **سند ۷ — دفترچه کنترل هزینه مالکیت (`TCO`) و دستورالعمل لغو/توقف سرویس‌های جاری**

### ۱۲.۲. تعهد امانت‌داری و چارچوب مالی پس از تحویل

* اولویت مطلق با استفاده از زیرساخت، شبکه داخلی، دامنه و مجوزهای موجود کارفرماست و هیچ هزینه پنهان یا پیش‌نیاز ابری اعلام‌نشده‌ای پس از توافق تحمیل نمی‌شود.
* راه‌اندازی و بهره‌برداری روزمره به هیچ عنوان مشروط به خرید قرارداد پشتیبانی نیست. رفع هرگونه عدم انطباق با دامنه مصوب در دوره تضمین بر عهده مجری است و در ۱۲ ماه اول پس از پذیرش نهایی، خدمات نگهداری صرفاً به صورت اختیاری، موردی و با سفارش کتبی مستقل کارفرما (در چارچوب سقف مصوب قرارداد) ارائه می‌گردد.

---

## ۱۳. دروازه `PoC` پیش از توافق، حدود ظرفیت، موارد خارج از دامنه و هزینه‌های ثالث

این بخش مستقیماً پیش‌شرط‌های پیش از امضای قرارداد در نامه رسمی کارفرما را شفاف‌سازی می‌کند:

### ۱۳.۱. چک‌لیست `PoC` کوتاه (۲ تا ۳ روزه) پیش از تعهد مالی قطعی

1. **راستی‌آزمایی `.pbix` واقعی روی `PBIRS`:** بازتولید گزارش نمونه در `Power BI Desktop (Optimized for Report Server)`، حذف `bim2bi.ir`، اتصال ویژوال سه‌بعدی به `Self-Hosted Speckle` در محیط تست و تأیید `Refresh` و عملکرد در مرورگر واقعی (و اخذ تأیید کتبی کارفرما برای هرگونه تغییر در ویژوال سه‌بعدی).
2. **بنچمارک ارائه‌دهندگان معتبر `API` ایرانی:** سنجش عملی دست‌کم دو ارائه‌دهنده پیشنهادی روی پرامپت‌های فارسی `4D/5D` و `Tool Calling` (بررسی تأخیر واقعی `TTFT` و `Total Latency`، کیفیت پاسخ فارسی، بازگشت دقیق فیلدهای مصرف توکن در رسید `API`، محدودیت نرخ `Rate Limit` و سیاست نگهداری داده).
3. **استعلام رسمی زیرساخت و مجوز از واحد `IT` کارفرما:** تعیین قطعی آرایش استقرار (آرایش الف با `VM` لینوکس مستقل یا آرایش ب با `Hyper-V` روی سرور فیزیکی) و تعیین وضعیت لایسنس `SQL Server` / `Power BI Report Server`.

### ۱۳.۲. جدول حدود ظرفیت و ترکیب آرشیو قابل پشتیبانی (جهت ثبت در پیوست قرارداد)

| پارامتر عملیاتی | حد پایه قابل پشتیبانی در سخت‌افزار پیشنهادی | توضیح و رفتار سامانه در صورت عبور از حد |
| :--- | :---: | :--- |
| **ظرفیت ورودی فعال هر پروژه** | تا `۵ گیگابایت` برای هر پروژه (`۵۰ گیگابایت` در ۱۰ پروژه) | جدا از فضای نسخه‌های قبلی، ایندکس‌ها و بکاپ؛ پایش لحظه‌ای دیسک در پنل |
| **حداکثر تعداد فایل در هر پروژه** | تا `۲,۵۰۰ فایل` فعال در نسخه جاری | نمایه‌سازی افزایشی بر پایه `sha256_hash` مانع تکرار پردازش می‌شود |
| **حداکثر حجم تک‌فایل** | `.mpp` تا `۱۵۰ مگابایت` \| `Excel` تا `۱۰۰ مگابایت` \| `PDF` تا `۳۰۰ مگابایت` | فایل‌های بزرگ‌تر در `Staging` با هشدار شفاف رد یا نیازمند تقسیم دوره‌ای می‌شوند |
| **سقف صفحات `OCR` در یک بار انتشار** | تا `۱,۰۰۰ صفحه` اسکن‌شده جدید در هر نوبت انتشار | اجرا در صف پس‌زمینه محدودشده روی `CPU` با نمایش درصد پیشرفت و `ETA` |
| **تعداد کاربران همزمان فعال** | تا `۲۵ کاربر` همزمان در کل سامانه (و `۸ کاربر` چت همزمان) | مدیریت صف درخواست‌ها بدون قفل شدن داشبورد `PBIRS` |

### ۱۳.۳. موارد صریحاً خارج از دامنه (`Out of Scope`)

* تصویرسازی مولد و تحلیل عکس کارگاه (مگر در صورت توافق صریح و الحاقیه مستقل).
* ادغام اطلاعاتی یا تحلیل تجمیعی بین پروژه‌های مختلف (پورتفولیو به معنای ۱۰+ فضای ایزوله است).
* ارسال یا ثبت خودکار درخواست خرید در سامانه تدارکات/مالی یا ارسال خودکار مکاتبات حقوقی/اداری.
* استفاده از `Power BI Service` ابری، `Microsoft Fabric`، اجاره `GPU` ابری یا سرویس‌های بیرونی بدون مجوز کتبی کارفرما.
* طراحی، توسعه و نگهداری اپلیکیشن دسکتاپ اختصاصی ویندوز یا نصاب‌های تک‌فایلی `.exe` (در صورت درخواست کارفرما در فاز جداگانه قابل تعریف است؛ مبنای تحویل این سند، بسته استاندارد `Docker Compose` و اسکریپت‌های شفاف `PowerShell` است).

### ۱۳.۴. ماتریس شفاف هزینه‌های ثالث و مجوزها

| ردیف | قلم هزینه یا مجوز | مسئول تأمین و پرداخت | وضعیت پیش‌فرض و ملاحظات قراردادی |
| :---: | :--- | :---: | :--- |
| **۱** | **سخت‌افزار سرور داخلی و شبکه خصوصی (`HTTPS` / دامنه داخلی)** | کارفرما | استفاده از زیرساخت داخلی موجود بدون اجاره سرور ابری یا `IP` عمومی جدید |
| **۲** | **مجوزهای `Microsoft` (`Windows Server 2022`، `SQL Server`، `PBIRS`، `Power BI Pro`)** | کارفرما | استفاده از مجوزهای موجود کارفرما؛ استعلام نهایی نسخه و `SA` در فاز `PoC` |
| **۳** | **مصرف `API` ارائه‌دهنده هوش مصنوعی ایرانی** | کارفرما | حساب و کلید مستقیماً تحت مالکیت کارفرما؛ کنترل سقف هزینه ماهانه هر پروژه از پنل `FinOps` |
| **۴** | **پشته نرم‌افزاری پورتال، `PostgreSQL`، `Redis`، `Flux v0.7.0`، `Speckle`، `OCR/ONNX`** | بدون هزینه مجوز ثالث | تمامی اجزا متن‌باز و تحویلی با فهرست کامل `SBOM` در سند ۶ |
