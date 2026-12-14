# کتابچه ۸: سایزینگ سخت‌افزار، سازگاری و لایسنسینگ `PBIRS` و ارزیابی ارائه‌دهندگان ایرانی `LLM`

این سند مرجع فنی طراحی ظرفیت، انطباق `Power BI Report Server (PBIRS)` و معیارهای انتخاب/پایش ارائه‌دهنده `LLM` برای استقرار کاملاً آفلاین (`Air-Gapped`) روی `Windows Server 2022 + Docker` است.

---

## ۱. سایزینگ سخت‌افزاری سرور (`۱۰` پروژه مستقل × `۵ GB` اینباکس)

### الف) برآورد حجم ذخیره‌سازی (`50 GB+` داده خام + نسخه‌ها + ایندکس‌ها + بکاپ)
| لایه ذخیره‌سازی | مسیر / محل نگهداری | محاسبه ظرفیت (`۱۰` پروژه) | توضیح فنی |
| :--- | :--- | :--- | :--- |
| داده‌های خام ورودی (`Inbox`) | `D:\BIM_Portal_Data\Projects\Proj_01..10\Inbox` | `10 × 5 GB = 50 GB` | سقف پیش‌فرض هر پروژه `input_quota_bytes = 5,368,709,120` بایت است. |
| نسخه‌ها، استیجینگ و آرتیفکت‌ها | `Staging\`, `Versions\`, `Artifacts\` | `100 – 150 GB` | نگهداری `۳` تا `۵` نسخه تاریخی برای هر پروژه به‌همراه خروجی‌های `PNG/Excel` کش‌شده. |
| پایگاه داده `PostgreSQL 16 + pgvector` + `Redis` + `Speckle` | حجم بومی لینوکس (`Docker volume / VHDX`) | `30 – 60 GB` | جداول `4D/5D`، بردارهای `768-D` (`ONNX INT8`)، ایندکس `pgvector` و `blobs` سه‌بعدی (هرگز روی `SMB` قرار نگیرد). |
| ایمیج‌های کانتینر و مدل‌های آفلاین | `Docker` + `D:\BIM_Portal_Data\Models` | `20 – 30 GB` | ایمیج‌های `backend/workers/portal/pg16/redis/caddy/speckle`، `PaddleOCR ONNX`، `multilingual-e5-int8` و `OpenJDK 17`. |
| بکاپ‌های دوره‌ای (`7` تا `14` نسخه چرخه‌ای) | `D:\BIM_Portal_Data\Backups` یا دیسک/NAS مجزا | `200 – 350 GB` | شامل `bim_portal_all.sql.gz`، `redis_dump.rdb`، `.env.backup` و اسنپ‌شات `Projects\` (`robocopy`). |
| **جمع کل فضای پیشنهادی** | **درایو سیستم + درایو داده `NVMe` + دیسک بکاپ** | **حداقل `500 GB` / توصیه‌شده `1 TB+`** | متناسب با اخطار `preflight.ps1` برای حداقل فضای آزاد پیش از نصب. |

### ب) مشخصات پیشنهادی `CPU`، `RAM` و دیسک (`Windows Server 2022 + Docker`)
| مؤلفه | حداقل قابل قبول (`Minimum`) | پیکربندی توصیه‌شده (`Recommended`) | بار هم‌زمان بالا (`High-Concurrency`) |
| :--- | :--- | :--- | :--- |
| **`CPU` (با `AVX2`)** | `8 vCPU` (`x86_64`) | `12 – 16 vCPU` (`Xeon Silver/Gold` یا `EPYC`) | `24+ vCPU` |
| **حافظه `RAM`** | `32 GB` | `64 GB ECC` | `96 – 128 GB ECC` |
| **دیسک سیستم (`C:\`)** | `100 GB NVMe SSD` | `150 GB NVMe SSD` | `200 GB NVMe SSD (RAID-1)` |
| **دیسک داده داغ (`D:\`)** | `300 GB NVMe SSD` | `1 TB NVMe SSD` | `2 TB NVMe SSD (RAID-10)` |
| **دیسک بکاپ مجزا** | `500 GB` | `1 TB Enterprise HDD / SAN` | `2 TB+ Enterprise Storage` |

* **توزیع حافظه `RAM` در پیکربندی توصیه‌شده (`64 GB`):** حدود `10–14 GB` برای `Windows Server 2022` و `PBIRS` + `SQL Server` میزبان متادیتا، حدود `24–32 GB` سقف اختصاص‌یافته به `WSL2 / Docker` (`PostgreSQL shared_buffers`, `pgvector`, `Redis AOF`, `FastAPI`, `celery-fast`, `celery-slow`, `Next.js`, `Speckle 2.20`)، و باقیمانده برای کش فایل‌های سیستم‌عامل.
* **کنترل منابع `CPU`:** کانتینر `celery-slow` در `docker-compose.prod.yml` به `cpus: "0.50"` محدود شده است تا پردازش `OCR` و نمایه‌سازی سنگین اسناد، پاسخ‌گویی `API` و گزارش‌های `PBIRS` را کند نکند.

---

## ۲. ماتریس سازگاری `PBIRS`، نکات `PBIR v2.0` / `SynchronizedPowerBiVisual` / `Speckle` و لایسنسینگ

### الف) ماتریس سازگاری فنی `Power BI Report Server (PBIRS)`
| قابلیت / مؤلفه در `.pbix` | وضعیت در `PBIRS` آفلاین | الزامات اصلاحی و استقرار |
| :--- | :--- | :--- |
| فرمت جدید `PBIR v2.0` (`Report/definition/`) | **پشتیبانی نمی‌شود** | بازسازی و ذخیره در `Power BI Desktop (Optimized for Report Server)` با ساختار کلاسیک `Report/Layout` (صفحات `STR`, `CASH FLOW-STR`, `Window Wall`, `Heavy Substructure`). |
| ویژوال `cardVisual` (نسخه جدید) | **پشتیبانی نمی‌شود** | جایگزینی با ویژوال استاندارد `Card` سازگار با `PBIRS`. |
| اتصال منبع داده (`Import` ایستا در برابر `DirectQuery/Views`) | **پشتیبانی کامل از `PostgreSQL Semantic Views`** | اتصال هر پروژه با نقش ایزوله `pbirs_reader_proj_XX` به `v_4d_delayed_activities`, `v_5d_cost_summary`, `fn_cashflow_str_summary` و جلوگیری از نشت متقابل پروژه‌ها. |
| باگ فیلتر متقاطع صفحه `Heavy Substructure` | **نیازمند اصلاح اجباری** | اصلاح ارجاع اشتباه به `Window Wall.Type` به `Heavy Substructure.Type` و راستی‌آزمایی با `scripts/pbix_sanitizer.py --verify-clean`. |
| ویژوال سه‌بعدی `SynchronizedPowerBiVisual` (`Speckle`) | **مشروط به حذف کلود و تأیید `PoC`** | حذف کامل `bim2bi.ir`، ایمیل و توکن‌های خام از `visual.json`؛ اتصال به `speckle/speckle-server:2.20` داخلی روی مسیر `https://{PORTAL_DOMAIN}/speckle` با `DISABLE_TRACKING=true` و `SPECKLE_DISABLE_TELEMETRY=true` پشت `Caddy forward_auth`. نسخه باینری `CustomVisual` باید فاقد بارگذاری `CDN`/تله‌متری بیرونی باشد. |
| احراز هویت یکپارچه (`Edge SSO`) و `Dynamic RLS` | **پشتیبانی کامل با `BimPortalCustomAuth`** | استفاده از `IAuthenticationExtension2` (`.NET Framework 4.8`) با اعتبارسنجی امضای `HMAC-SHA256` روی هدرهای `X-BIM-User`, `X-BIM-Ts`, `X-BIM-Sig` (پنجره ۶۰ ثانیه) و ارسال هویت به تابع `USERNAME()` در `DAX`؛ مسدودسازی دسترسی مستقیم به پورت `8080` در فایروال ویندوز. |

### ب) الزامات لایسنسینگ `PBIRS` در محیط بدون اینترنت (`Air-Gapped`)
| مسیر لایسنس مایکروسافت | سازگاری با محیط کاملاً آفلاین | پوشش کاربران پورتال (`Viewer`) | نیاز به لایسنس `Power BI Pro` |
| :--- | :--- | :--- | :--- |
| **`SQL Server Enterprise Edition` + `Software Assurance (SA)` فعال** | **کامل (توصیه‌شده)** — کلید و لایسنس به صورت آفلاین روی سرور هسته‌ای (`Per-Core`، حداقل `۴` هسته) اعمال می‌شود. | تمام کاربران داخلی احرازشده از طریق پورتال و `BimPortalCustomAuth` بدون لایسنس انفرادی مجاز به مشاهده گزارش هستند. | **بله**، صرفاً برای **تولیدکنندگان و منتشرکنندگان گزارش (`.pbix` Authors)** هنگام کار با `Power BI Desktop (RS)`. |
| **`Power BI Premium Capacity (P-SKU)` / `Microsoft Fabric (F64+)`** | **محدود در `Air-Gapped`** — دریافت و تمدید شناسه ظرفیت نیازمند اتصال/حساب ابری سازمانی مایکروسافت است. | کاربران مشاهده‌کننده در ظرفیت پوشش داده می‌شوند. | **بله**، برای نویسندگان گزارش (`Pro`). |

> **نکته حقوقی و قراردادی:** هزینه لایسنس `SQL Server Enterprise + SA` یا `Power BI Pro` نویسندگان باید در برآورد لایسنس کارفرما به صورت مجزا لحاظ شود؛ سایر اجزای سامانه (`FastAPI`, `PostgreSQL 16 + pgvector`, `Redis 7`, `Celery`, `Next.js`, `Caddy`, `Speckle 2.20`, `ONNX Runtime`, `PaddleOCR`) متن‌باز هستند (مطابق [کتابچه ۶](06_sbom_and_licenses.md)).

---

## ۳. ماتریس ارزیابی ارائه‌دهندگان ایرانی `LLM` و پشتیبان `CPU-First`

سامانه از طریق آداپتور استاندارد `OpenAI-Compatible` (`backend/app/llm/adapter.py`) و پنل ادمین (`/api/v1/admin/llm-providers`) امکان تعریف و تعویض بدون تغییر کد بین ارائه‌دهندگان ایرانی را فراهم می‌کند.

### الف) معیارهای مقایسه و وضعیت ارزیابی
| گزینه / ارائه‌دهنده | کیفیت فارسی و `Tool-Calling` | مدل قیمت‌گذاری و کالیبراسیون توکن | محدودیت نرخ (`RPM/TPM`) و `TTFT` | حریم خصوصی و نگهداری داده |
| :--- | :--- | :--- | :--- | :--- |
| **`Khoosha` (کوشا)** | مناسب برای فارسی فنی و خلاصه‌سازی؛ در `JSON/Tool-Calling` نیازمند تست مدل سریع در برابر اصلی با `poc_llm_benchmark.py`. | نرخ‌بندی بر پایه `1K` توکن ورودی/خروجی (`rate_in_micros_per_1k` / `rate_out_micros_per_1k` به `BIGINT micros`) + تنظیم `tokenizer_calibration` در برابر `tiktoken`. | وابسته به سطح اشتراک سازمانی (`RPM/TPM`)؛ در پاسخ‌های ترکیبی (`HYBRID_ACCEPTANCE`) باید `TTFT <= 2.5s` با بنچمارک زنده راستی‌آزمایی شود. | نیازمند توافق‌نامه سطح سازمانی (`Zero Data Retention` و عدم استفاده در آموزش مدل)؛ در سمت سامانه کلیدها با `Fernet` رمزنگاری شده و فایل خام هرگز ارسال نمی‌شود. |
| **`GapGPT` (گپ‌جی‌پی‌تی)** | دسترسی به مدل‌های چندگانه `fast_model_name` و `primary_model_name` از یک `Base URL` واحد؛ کیفیت بالا در تحلیل فارسی و خروجی سه‌بخشی. | مدل اعتباری/توکنی با قیمت متغیر بر اساس مدل انتخابی؛ رسید قطعی ارائه‌دهنده (`provider_input_tokens`, `provider_output_tokens`, `provider_cached_tokens`) با `flux_call_receipts` تطبیق داده می‌شود. | دارای سقف‌های پلکانی `RPM/TPM`؛ مکانیزم `HELD_UNKNOWN` در `FinOps` ریسک قطع یا تایم‌اوت شبکه را کنترل و تسویه (`RECONCILED`) می‌کند. | عبور ترافیک از درگاه واسط؛ لذا الزام به فعال‌سازی `TLS`، بستن لاگ متن کامل، و ارسال صرفاً قطعات فشرده `Flux` (`<= 6,000` توکن) با سانسور خودکار اسرار برقرار است. |
| **ارائه‌دهنده بومی اختصاصی / `Private vLLM`** | قابل تنظیم با مدل‌های متن‌باز فارسی/چندزبانه (مانند خانواده `Qwen2.5/3` یا `Llama`)؛ کنترل کامل روی نسخه مدل. | هزینه ثابت سرور/GPU داخلی یا قرارداد اختصاصی بدون نرخ متغیر بر توکن (قابل ثبت با نرخ صفر یا داخلی در `FinOps`). | بدون محدودیت نرخ بیرونی (`RPM` محدود به ظرفیت سرور داخلی) و کمترین نوسان `TTFT` درون‌شبکه‌ای. | بیشترین سطح محرمانگی (**داده از شبکه کارفرما خارج نمی‌شود**)؛ ایده‌آل برای پروژه‌های با طبقه‌بندی محرمانه بالا. |
| **حالت بدون `LLM` (`CPU-First Fallback`)** | پاسخ‌های تحلیلی آزاد تولید نمی‌شود؛ خروجی قطعی مبتنی بر الگوهای استاندارد سرور (`AssistantOrchestrator`) و ارجاعات دقیق ارائه می‌شود. | **`0` هزینه `API`** (`ZERO_CALL` یا توقف بودجه `hard_stop_reached`). | تاخیر پایین و پایدار روی `CPU` داخلی بدون وابستگی به اینترنت یا درگاه بیرونی. | ۱۰۰٪ محلی؛ هیچ داده‌ای به خارج از سرور ارسال نمی‌شود. |

### ب) سازوکار پشتیبان `CPU-First` در زمان قطع `API` یا اتمام بودجه
1. **عدم توقف عملیات مهندسی و گزارش‌گیری:** موتورهای محاسباتی `PostgreSQL 16` (`4D/5D/CASH FLOW-STR`)، داشبوردهای `PBIRS`، مدل سه‌بعدی `Speckle`، نرمال‌سازی فارسی، `PaddleOCR ONNX`، بردارسازی `ONNX INT8 multilingual-e5-int8`، و بازخوانی/دانلود فایل‌های `PNG` و `Excel` ذخیره‌شده (`ZERO_TOKEN_ARTIFACT_OPEN`) به‌طور کامل روی `CPU` محلی ادامه می‌یابند.
2. **پایداری چت‌بات در قطعی شبکه:** در صورت بروز خطای اتصال (`LLMProviderUnavailableError`) یا رسیدن به سقف بودجه ماهانه پروژه (`ProjectBudgetExceededError`)، رزروهای نامعلوم با وضعیت `HELD_UNKNOWN` ثبت شده و سامانه بدون خطای `500`، خروجی عددی قطعی (`calculated_numbers`) و شواهد سندی بازیابی‌شده (`document_evidence`) را به همراه وضعیت قفل‌شده اقلام «تأیید نشده» به کاربر نمایش می‌دهد.
3. **دستورالعمل بنچمارک پیش از قرارداد نهایی:** پیش از انتخاب نهایی ارائه‌دهنده، اسکریپت `tests/poc/poc_llm_benchmark.py` را با کلید واقعی و ریت‌لیمیت قراردادی کارفرما اجرا کنید تا مقادیر واقعی `TTFT`، `Total Latency`، دقت `Tool-Calling` و ضریب `tokenizer_calibration` در گزارش پذیرش ثبت شوند.
