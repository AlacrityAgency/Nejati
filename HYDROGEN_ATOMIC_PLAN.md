# برنامه اجرای اتمیک کدنویسی برای عامل هیدروژن (`HYDROGEN_ATOMIC_PLAN`)

**مبنای مرجع:** وایت‌پیپر معماری نسخه `۴.۰` ([bim_4d_5d.md](file:///Users/dazzle/Desktop/Nejati/bim_4d_5d.md)) + الزامات رسمی کارفرما ([portfolio-bim-proposal-fa-v5.pdf](file:///Users/dazzle/Desktop/Nejati/portfolio-bim-proposal-fa-v5.pdf)) + ممیزی فایل گزارش واقعی ([-3338294583669416189_153348618016370.pbix](file:///Users/dazzle/Desktop/Nejati/-3338294583669416189_153348618016370.pbix))

**مخاطب هدف:** عامل پیاده‌سازی **هیدروژن (`Hydrogen`)** جهت کدنویسی مرحله‌به‌مرحله، بدون ابهام و قابل راستی‌آزمایی تمام اجزای سامانه.

---

## ۱. پروتکل اجرای اتمیک هیدروژن (`Hydrogen Execution Protocol`)

هیدروژن موظف است این پروژه را دقیقاً به ترتیب فازها و تسک‌های اتمیک (`T0.1` تا `T10.5`) پیاده‌سازی کند و قوانین تغییرناپذیر زیر را در هر تسک رعایت نماید:

1. **مرز اتمیک هر تسک:** هر تسک فقط فایل‌های ذکرشده در بخش `Files to Create/Modify` همان تسک را بسازد یا ویرایش کند؛ وابستگی‌های پیش‌نیاز (`Depends On`) باید پیش‌تر پاس شده باشند.
2. **راستی‌آزمایی واقعی پیش از عبور (`Independent Oracle Verification`):** هیچ تسکی بدون اجرای واقعی دستور `Verification` و مشاهده خروجی مطابق `Expected Output` تمام‌شده تلقی نمی‌شود. شبیه‌سازی خروجی تست یا حذف/تضعیف `assert` اکیداً ممنوع است.
3. **منع مطلق محاسبه توسط `LLM`:** مدل زبانی در هیچ نقطه‌ای از کد مجاز به جمع/ضرب/تقسیم اعداد مهندسی یا نوشتن مقادیر عددی درون مشخصات نمودار (`ECharts`/`Excel`) نیست؛ همه اعداد فقط از کوئری‌های فقط‌خواندنی `PostgreSQL` (`Semantic Views`) می‌آیند.
4. **منع مطلق `PostgreSQL` روی `SMB`:** دیتای `PostgreSQL 16`، ایندکس‌های `pgvector`/`FTS`، `Redis AOF` و آبجکت‌های `Speckle` صرفاً روی دیسک بومی لینوکس (`ext4` / `docker volume` روی `VHDX`) قرار می‌گیرند. فقط پوشه‌های `Projects\{Proj_XX}\Inbox|Staging|Versions|Artifacts`، `Backups` و `Diagnostics` روی `SMB` ویندوز مانت می‌شوند.
5. **عدم نشت کلید، رمز یا تله‌متری:** هیچ توکن واقعی، رمز عبور، ایمیل یا کلید `API` در کد، کانفیگ نمونه، لاگ یا فایل `.pbix` ذخیره نشود؛ تمام فراخوانی‌های `analytics.speckle.systems` و `bim2bi.ir` باید حذف و مسدود شوند.
6. **تضمین آفلاین و بی‌نیاز از `GPU`:** کل پشته پردازش (`MPXJ`، `PaddleOCR ONNX`، `ONNX INT8 Embedding`، `ECharts SSR + Sharp` و `tiktoken`) باید در محیط بدون اینترنت (`Air-Gapped`) و صرفاً روی `CPU` کار کند.

---

## ۲. ساختار قطعی مخزن کد (`Canonical Repository Tree`) و پشته فناوری

### ۲.۱. پشته فناوری قفل‌شده (`Pinned Tech Stack`)

* **بک‌اند و هسته `Flux`:** `Python 3.12` + `FastAPI` + `SQLAlchemy 2.0` (`asyncpg` برای `API` و `psycopg3` برای کوئری همزمان/مهاجرت) + `Pydantic v2` + `argon2-cffi` + `redis-py`
* **هسته بهینه‌سازی توکن:** ماژول‌های `Flux v0.7.0` (`Apache-2.0`) بدون بخش‌های `CUDA`/`web_session`/`google_tools`
* **ورکرهای پردازش پس‌زمینه (`CPU`):** `Celery 5.x` + `JPype1` + `MPXJ` (برای خوانش مستقیم `.mpp`) + `OpenPyXL` + `PyMuPDF` (`fitz`) + `PaddleOCR` (`onnxruntime` نسخه `CPU`) + مدل `ONNX INT8` چندزبانه ۷۶۸بعدی + `Node.js 20 LTS` (`echarts` `SSR` + `sharp` + فونت `Vazirmatn`)
* **پایگاه داده و صف:** `PostgreSQL 16` + افزونه `pgvector` (`>= 0.7`) + `Redis 7` (`AOF` فعال)
* **فرانت‌اند پورتال:** `Next.js` (`App Router`, `TypeScript`, `Tailwind CSS`, `RTL`, فونت محلی `Vazirmatn` بدون فونت گوگل آنلاین)
* **سرویس `BIM` و گزارش:** `Power BI Report Server` (`Windows Server 2022`) + افزونه `IAuthenticationExtension2` (`.NET Framework 4.8` / `C#`) + `Self-Hosted Speckle Server` (`Docker`) + `Caddy` / `IIS ARR` (`Reverse Proxy` با `Edge Auth`)

### ۲.۲. درخت قطعی پوشه‌ها

```text
bim-portal/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config.py, security.py, redis_client.py, db.py, logging_redact.py
│   │   ├── iam/           # router.py, service.py, schemas.py, audit.py
│   │   ├── edge_auth/     # router.py (/internal/auth/verify for Reverse Proxy & PBIRS/Speckle)
│   │   ├── projects/      # router.py, workspace_switch.py, provisioning.py
│   │   ├── ingestion/     # validators.py, mapping_loader.py, publisher.py, pbirs_client.py
│   │   ├── rag/           # normalizer_fa.py, retriever.py, conflict_detector.py
│   │   ├── llm/           # adapter.py, intent_router.py, orchestrator.py, tool_runner.py
│   │   ├── analytics/     # sql_tools.py, unit_guard.py, artifact_store.py
│   │   └── finops/        # budget_ledger.py, calibration.py, router.py, export_xlsx.py
│   ├── pyproject.toml
│   └── Dockerfile
├── flux_core/
│   ├── __init__.py
│   ├── retrieval.py       # build_pack + tokenizer calibration
│   ├── sources.py         # SourceIndex (sha256_hash) + secret rejection
│   ├── workspace.py       # resolve_jailed_path + clean_text PII/secret regex
│   ├── repomap.py         # BIM 4D/5D/Procurement/Docs compact graph + PageRank
│   ├── surgical.py        # <flux-edit> SEARCH/REPLACE patch engine
│   ├── plan_act.py        # Read-only Plan/Act gate before human approval
│   ├── sentinel.py        # ContextSentinel project invariant compressor
│   ├── context.py         # admit_context budget gate
│   ├── budget.py          # SharedBudget micros ledger & Reconcile logic
│   └── tokenizer_cache/   # Offline o200k_base tiktoken BPE files
├── workers/
│   ├── celery_app.py
│   ├── tasks_ingest.py    # SMB polling watcher + .mpp/.xlsx/.pbix staging
│   ├── tasks_ocr_rag.py   # PyMuPDF + PaddleOCR ONNX + ONNX INT8 embedding
│   ├── chart_renderer/    # Node.js ECharts SSR SVG + Sharp PNG + Vazirmatn local fonts
│   ├── mpp_extractor.py   # JPype + MPXJ JVM bridge
│   ├── excel_renderer.py  # OpenPyXL 3-sheet workbook + native Excel chart
│   └── Dockerfile
├── portal/
│   ├── src/
│   │   ├── app/           # login, change-password, workspace/[projectCode], operator, admin
│   │   ├── components/    # SplitViewport, PbirsIframe, AssistantPanel, ChartModal, SurgicalEditor
│   │   └── lib/           # api-client.ts, rtl-helpers.ts
│   ├── public/fonts/      # Vazirmatn-*.woff2 (100% local)
│   ├── package.json
│   └── Dockerfile
├── db/
│   ├── migrations/
│   │   ├── 001_core_iam_finops.sql
│   │   ├── 002_project_schema_template.sql
│   │   ├── 003_semantic_views_and_fn.sql
│   │   └── 004_rls_policies.sql
│   └── provision_projects.py
├── pbirs_sso/
│   ├── BimPortalCustomAuth/  # C# .NET Framework 4.8 IAuthenticationExtension2
│   ├── rsreportserver.config.template
│   └── Caddyfile.template
├── infra/
│   ├── docker-compose.dev.yml
│   ├── docker-compose.prod.yml
│   ├── docker-compose.speckle.yml
│   ├── Makefile
│   └── .env.example
├── scripts/
│   ├── preflight.ps1
│   ├── install.ps1
│   ├── upgrade.ps1
│   ├── rollback.ps1
│   ├── backup.ps1
│   ├── restore.ps1
│   ├── uninstall.ps1
│   ├── collect-diagnostics.ps1
│   ├── pbix_sanitizer.py
│   └── build-offline-bundle.sh
├── tests/
│   ├── poc/               # poc_pbix_inspect.py, poc_llm_benchmark.py
│   ├── unit/
│   ├── integration/
│   ├── acceptance/        # test_ac1..test_ac6, test_sla_load.py
│   └── synthetic_data_gen/
└── docs/                  # Runbooks 01..07 (Persian Markdown)
```

### ۲.۳. پورت‌های داخلی و متغیرهای محیطی اجباری (`.env.example`)

| سرویس در `Docker` / میزبان | پورت داخلی | توضیح اتصال |
| :--- | :---: | :--- |
| `reverse-proxy` (`Caddy` / `IIS ARR`) | `443` | تنها نقطه ورود بیرونی (`HTTPS`) |
| `portal` (`Next.js`) | `3000` | پشت `Reverse Proxy` در `/` |
| `backend` (`FastAPI`) | `8000` | پشت `Reverse Proxy` در `/api/*` و `/internal/auth/verify` |
| `postgres` (`PostgreSQL 16 + pgvector`) | `5432` | شبکه داخلی داکر + دسترسی محدود فقط‌خواندنی `PBIRS` روی شبکه خصوصی |
| `redis` (`Redis 7`) | `6379` | فقط شبکه داخلی داکر |
| `speckle-server` (`Self-Hosted`) | `3001` | پشت `Reverse Proxy` و `Edge Auth` در `/speckle/*` |
| `pbirs` (`Windows Server 2022`) | `8080` (`HTTP` داخلی) | پشت `Reverse Proxy` و `Edge Auth` در `/reports/*` |

متغیرهای کلیدی `.env.example` (بدون مقدار واقعی رمز): `APP_ENV`, `MOCK_PBI_MODE`, `PORTAL_DOMAIN`, `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `REDIS_URL`, `JWT_LOCAL_SIGNING_KEY`, `PROVIDER_KEY_ENC_SECRET`, `PBIRS_INTERNAL_URL`, `PBIRS_SSO_SHARED_SECRET`, `SPECKLE_INTERNAL_URL`, `PROJECTS_SMB_MOUNT_PATH`, `ARTIFACTS_JAIL_ROOT`, `OCR_CONFIDENCE_THRESHOLD=0.65`, `EMBEDDING_ONNX_MODEL_PATH`, `TIKTOKEN_CACHE_DIR`.

---

## ۳. فازهای اجرای اتمیک (`Phases 0 to 10`)

### فاز ۰: ابزارهای دروازه `PoC` پیش از قرارداد و اسکلت مخزن

#### `T0.1` — ساخت اسکریپت‌های `PoC` ممیزی `.pbix` و بنچمارک ارائه‌دهندگان ایرانی
* **Depends On:** هیچ
* **Files to Create/Modify:** `tests/poc/poc_pbix_inspect.py`, `tests/poc/poc_llm_benchmark.py`
* **Exact Technical Contract:**
  * `poc_pbix_inspect.py`: فایل `.pbix` ورودی را به‌عنوان `ZIP` باز کند، ساختار `PBIR` در مقابل ساختار کلاسیک را تشخیص دهد، هرگونه `URL` بیرونی (`bim2bi.ir`, `speckle.systems`)، توکن متنی (`token`) و ایمیل هاردکدشده در `visual.json` را گزارش دهد و فایل‌های `CustomVisual` را لیست کند.
  * `poc_llm_benchmark.py`: روی فهرست ارائه‌دهندگان ایرانی (`OpenAI-compatible` یا `HTTP` تعریف‌شده در فایل تنظیمات ورودی)، ۵ پرامپت فارسی `4D/5D` و `Tool Calling` اجرا کند و `TTFT` (میلی‌ثانیه)، `total_latency_ms`، پشتیبانی از `JSON Tool Call`، وجود فیلد رسمی `usage.prompt_tokens` / `usage.completion_tokens` و نسبت کالیبراسیون به `o200k_base` را به‌صورت جدول `JSON/Markdown` چاپ کند.
* **Verification Command & Expected Output:**
  ```bash
  python3 tests/poc/poc_pbix_inspect.py "/Users/dazzle/Desktop/Nejati/-3338294583669416189_153348618016370.pbix"
  ```
  خروجی باید `PBIR v2.0`، ۳ توکن متنی، `https://bim2bi.ir`، `57` ویژوال و ارجاع `Window Wall` در صفحه `Heavy Substructure` را با کد خروج `0` گزارش دهد.
* **Pitfalls & Guardrails:** هرگز کلید `API` یا توکن کامل استخراج‌شده را در لاگ عمومی چاپ نکنید (در خروجی `poc_pbix_inspect.py` توکن را ماسک‌شده `[REDACTED_TOKEN_LEN=42]` نمایش دهید).

#### `T0.2` — راه‌اندازی اسکلت `Monorepo`، `Makefile` و فایل `.env.example`
* **Depends On:** `T0.1`
* **Files to Create/Modify:** `infra/.env.example`, `infra/Makefile`, `backend/pyproject.toml`, `portal/package.json`, `.gitignore`
* **Exact Technical Contract:** ایجاد ساختار پوشه‌های بخش ۲.۲، تعریف متغیرهای کامل `.env.example` بدون هیچ رمز واقعی، و تعریف هدف‌های `make dev-up`, `make test`, `make build-amd64`, `make bundle-offline` در `infra/Makefile`.
* **Verification Command & Expected Output:**
  ```bash
  python3 -c "import pathlib; assert pathlib.Path('infra/.env.example').exists() and pathlib.Path('infra/Makefile').exists()" && make -C infra -n dev-up
  ```
  دستور باید بدون خطای مسیر یا سینتکس خروجی `dry-run` چاپ کند.
* **Pitfalls & Guardrails:** مقادیر `.env` واقعی باید در `.gitignore` مسدود شوند.

#### `T0.3` — پیکربندی `Docker Compose` توسعه (`macOS`) و تولید (`linux/amd64` + جداسازی `SMB`)
* **Depends On:** `T0.2`
* **Files to Create/Modify:** `infra/docker-compose.dev.yml`, `infra/docker-compose.prod.yml`, `infra/docker-compose.speckle.yml`, `backend/Dockerfile`, `workers/Dockerfile`, `portal/Dockerfile`
* **Exact Technical Contract:**
  * در `docker-compose.prod.yml` سرویس‌های `postgres` (ایمیج `pgvector/pgvector:pg16`)، `redis` (`redis:7-alpine` با `--appendonly yes`)، `backend`، `celery-fast`، `celery-slow` (دارای محدودیت `cpus: "0.50"` یا معادل سهمیه `CPU` قابل تنظیم تا ۵۰٪ هسته‌ها)، `portal` و `caddy` تعریف شوند.
  * ولوم دیتای `postgres_data` و `redis_data` و `speckle_data` **منحصراً روی ولوم بومی لینوکس** تعریف شود و ولوم پروژه‌ها (`PROJECTS_SMB_MOUNT_PATH`) صرفاً به `backend` و `workers` برای `Inbox/Staging/Artifacts` متصل گردد.
  * فایل `Dockerfile` سرویس `workers` شامل `OpenJDK 17` (برای `MPXJ`)، `Node.js 20` + `Sharp` + `ECharts`، `PaddleOCR ONNX` و فونت محلی `Vazirmatn` بدون نیاز به دانلود اینترنتی در زمان اجرا باشد.
* **Verification Command & Expected Output:**
  ```bash
  docker compose -f infra/docker-compose.prod.yml --env-file infra/.env.example config --quiet
  ```
  خروجی باید با کد خروج `0` معتبرسنجی شود.
* **Pitfalls & Guardrails:** ولوم `postgres_data` را به مسیر مانت `SMB` بایند نکنید؛ همیشه `platform: linux/amd64` را برای بیلد تولید پشتیبانی کنید.

#### `T0.4` — ابزار پاک‌سازی و بررسی سازگاری فایل `.pbix`
* **Depends On:** `T0.1`
* **Files to Create/Modify:** `scripts/pbix_sanitizer.py`, `tests/unit/test_pbix_sanitizer.py`
* **Exact Technical Contract:** اسکریپت باید با استفاده از `poc_pbix_inspect` اطمینان حاصل کند فایل `.pbix` خروجی قبل از استقرار فاقد هرگونه `bim2bi.ir`، توکن متنی، ایمیل و `URL` تله‌متری `analytics.speckle.systems` است (حالت `--verify-clean` با کد خروج غیرصفر در صورت وجود هرگونه نشت) و گزارش دقیق اختلاف ساختار (`PBIR` در برابر فرمت کلاسیک `Report Server`) را بدهد.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_pbix_sanitizer.py -v
  ```
  تست روی `.pbix` آلوده باید `FAIL/DETECTED` و روی نسخه پاک‌سازی‌شده موقت `CLEAN` برگرداند.
* **Pitfalls & Guardrails:** دستکاری مستقیم باینری `DataModel` در `.pbix` بدون `Power BI Desktop` ناامن است؛ این اسکریپت نقش ممیزی خودکار و جایگزینی امن تنظیمات متادیتای `URL` در `visual.json` (پیش از ذخیره نهایی در `PBIRS Desktop`) را دارد.

---

### فاز ۱: لایه پایگاه داده `PostgreSQL 16`، اسکیمای `10+` پروژه، نگاشت `M:N` و `RLS`

#### `T1.1` — پیاده‌سازی مهاجرت هسته مرکزی `core_iam_finops`
* **Depends On:** `T0.3`
* **Files to Create/Modify:** `db/migrations/001_core_iam_finops.sql`
* **Exact Technical Contract:** پیاده‌سازی دقیق ۷ جدول بخش ۵.۱ وایت‌پیپر `v4.0`: `projects`, `users`, `project_memberships`, `llm_providers`, `flux_project_budgets` (با کلید ترکیبی `(project_id, period_key)` و ستون محاسباتی `hard_stop_reached`), `flux_call_receipts` (با `FOREIGN KEY (project_id, period_key)` و فیلدهای `ttft_ms` و `total_latency_ms`), `security_audit_logs`. ایندکس‌های مناسب روی `project_id`, `created_at`, `settlement_status`.
* **Verification Command & Expected Output:**
  اجرای `psql` علیه کانتینر `postgres` و تأیید وجود هر ۷ جدول و تست `INSERT` با عبور `spent + reserved + unknown >= cap` برای اطمینان از `hard_stop_reached = TRUE`.
* **Pitfalls & Guardrails:** ستون‌های مالی فقط `BIGINT` (`micros`) باشند؛ از `FLOAT` یا `DOUBLE PRECISION` برای پول استفاده نکنید.

#### `T1.2` — قالب اسکیمای پارامتریک `proj_XX` و ابزار ساخت ۱۰+ فضای پروژه
* **Depends On:** `T1.1`
* **Files to Create/Modify:** `db/migrations/002_project_schema_template.sql`, `db/migrations/003_semantic_views_and_fn.sql`, `db/provision_projects.py`, `tests/integration/test_db_provisioning.py`
* **Exact Technical Contract:**
  * پیاده‌سازی کامل ۱۲ دسته جدول بخش ۵.۲ وایت‌پیپر `v4.0` به‌صورت پارامتریک (`{SCHEMA_NAME}`): `data_versions`, `dim_calendar`, `bim_elements`, `schedule_activities`, `bim_4d_links`, `task_daily_weights` (بدون `COALESCE` در `PK`), `element_daily_cashflow`, `bim_5d_cost_ledger`, `procurement_items`, `document_blobs`, `document_chunks` (با ایندکس `GIN` روی `tsv_persian` و `HNSW` روی `embedding_vec`), `version_documents`, `procurement_activity_links`, `procurement_evidence_links`, `activity_boq_links`, `saved_artifacts`, `chat_sessions`, `chat_messages`.
  * پیاده‌سازی تابع `fn_cashflow_str_summary` و ویوهای معنایی مشترک با `Power BI` (`v_4d_delayed_activities`, `v_5d_cost_summary`, `v_procurement_overdue_chain`).
  * اسکریپت `provision_projects.py` قابلیت ساخت `proj_01` تا `proj_10` (و بیشتر) را به‌صورت `idempotent` داشته باشد و در جدول `core_iam_finops.projects` ثبت کند.
* **Verification Command & Expected Output:**
  ```bash
  python3 db/provision_projects.py --count 10 && pytest tests/integration/test_db_provisioning.py -v
  ```
  وجود دقیقاً ۱۰ اسکیمای ایزوله `proj_01`..`proj_10` و اجرای موفق `fn_cashflow_str_summary` با تطابق نرخ یورو تأیید شود.
* **Pitfalls & Guardrails:** کلیدهای خارجی بین `task_daily_weights` و `schedule_activities` و بین `element_daily_cashflow` و `bim_elements` الزاماً برقرار باشند؛ هیچ جدولی بدون `version_id` رها نشود.

#### `T1.3` — سیاست‌های `Row-Level Security` (`RLS`) و رول‌های دسترسی دیتابیس
* **Depends On:** `T1.2`
* **Files to Create/Modify:** `db/migrations/004_rls_policies.sql`, `tests/integration/test_rls_isolation.py`
* **Exact Technical Contract:**
  * ایجاد رول فقط‌خواندنی برنامه `bim_readonly_app` (بدون دسترسی `SUPERUSER` یا `BYPASSRLS`) برای اجرای کوئری‌های تحلیلی چت‌بات و رول محدود پروژه `pbirs_reader_{project_code}` (با دسترسی `SELECT` صرفاً به ویوهای اسکیمای همان پروژه برای `Power BI Report Server`).
  * فعال‌سازی `ENABLE ROW LEVEL SECURITY` و `FORCE ROW LEVEL SECURITY` روی جداول پروژه با بررسی `app.allowed_domains` (طبق بخش ۵.۴ وایت‌پیپر).
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_rls_isolation.py -v
  ```
  تست باید اثبات کند: (۱) اگر `app.allowed_domains = '4D_PLANNING'` باشد، کوئری روی `bim_5d_cost_ledger` و `procurement_items` و `version_documents` صفر ردیف برمی‌گرداند؛ (۲) رول `pbirs_reader_proj_01` هنگام کوئری زدن به `proj_02` خطای `permission denied for schema proj_02` می‌گیرد.
* **Pitfalls & Guardrails:** بدون `FORCE ROW LEVEL SECURITY` ممکن است مالک جدول از `RLS` عبور کند؛ مالکیت جداول را به یک رول ادمین جدا بدهید و اپلیکیشن را با `bim_readonly_app` متصل کنید.

#### `T1.4` — لایه دسترسی دیتابیس در `FastAPI` و مدیریت امن تراکنش `SET LOCAL`
* **Depends On:** `T1.3`
* **Files to Create/Modify:** `backend/app/core/config.py`, `backend/app/core/db.py`, `tests/unit/test_db_session_scope.py`
* **Exact Technical Contract:** پیاده‌سازی `get_project_ro_session(project_schema, allowed_domains)` که در ابتدای هر تراکنش فقط‌خواندنی، `search_path` را به اسکیمای همان پروژه محدود کرده (`SET LOCAL search_path TO {validated_schema}, pg_catalog`)، `SET LOCAL ROLE bim_readonly_app` و `SET LOCAL app.allowed_domains = ...` را با پارامتر امن (`whitelist` نام اسکیما مطابق الگوی `^proj_[0-9]{2,4}$`) اعمال می‌کند و تایم‌اوت `statement_timeout = '10000ms'` می‌گذارد.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_db_session_scope.py -v
  ```
  تست اثبات کند پس از پایان یا `rollback` تراکنش، `search_path` و `app.allowed_domains` به هیچ وجه به درخواست بعدی روی همان کانکشن پول نشت نمی‌کنند.
* **Pitfalls & Guardrails:** هرگز نام اسکیما را از ورودی کاربر بدون تطبیق با رجیستری `core_iam_finops.projects` داخل `SQL` نگذارید.

#### `T1.5` — جدول تقویم شمسی-میلادی شنبه‌محور (`dim_calendar`)
* **Depends On:** `T1.2`
* **Files to Create/Modify:** `backend/app/ingestion/calendar_builder.py`, `tests/unit/test_jalali_saturday.py`
* **Exact Technical Contract:** ساخت و پرکردن جدول `dim_calendar` برای بازه سال‌های پروژه با تبدیل دقیق میلادی به شمسی (با `jdatetime`) و محاسبه دقیق `week_saturday_date` (جمع‌بندی هفتگی روی شنبه‌ها مطابق `DATES.Saturday` در `.pbix`).
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_jalali_saturday.py -v
  ```
  تست تاریخ‌های مرزی کبیسه و شروع هفته شنبه‌محور را راستی‌آزمایی کند.
* **Pitfalls & Guardrails:** در پایتون دوشنبه روز `0` و شنبه روز `5` است؛ فرمول برگشت به شنبه (`offset = (d.weekday() - 5) % 7`) را با تست‌های مرزی قفل کنید.

---

### فاز ۲: احراز هویت، `IAM`، کنترل دسترسی (`RBAC`)، `Edge Auth` و قطع آنی نشست

#### `T2.1` — سرویس احراز هویت، هش `Argon2` و اجبار تغییر رمز موقت
* **Depends On:** `T1.4`
* **Files to Create/Modify:** `backend/app/core/security.py`, `backend/app/core/redis_client.py`, `backend/app/iam/auth_router.py`, `tests/integration/test_auth_flow.py`
* **Exact Technical Contract:**
  * اندپوینت‌های `POST /api/v1/auth/login`, `POST /api/v1/auth/change-password`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`.
  * ذخیره هش رمز صرفاً با `Argon2id` (بدون ذخیره یا لاگ کردن متن خوانای رمز).
  * ایجاد توکن نشست (`HttpOnly; Secure; SameSite=Lax`) با `sid` تصادفی در `Redis` حاوی: `user_id`, `session_epoch`, `active_project_id` (ابتدا `NULL` یا تنها پروژه مجاز), `is_system_admin`, `must_change_password`.
  * در صورت `must_change_password = TRUE` تمام مسیرهای غیر از `/auth/change-password` و `/auth/logout` باید کد `403 PASSWORD_CHANGE_REQUIRED` بدهند.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_auth_flow.py -v
  ```
  تست ورود با رمز موقت، رد دسترسی به `API` پروژه پیش از تغییر رمز، تغییر رمز و دسترسی موفق را بررسی کند.
* **Pitfalls & Guardrails:** هیچ رمز موقتی بعد از صفحه ایجاد/بازنشانی ادمین دوباره قابل مشاهده یا بازگردانی نباشد.

#### `T2.2` — پنل `API` مدیریت حساب‌ها (`Admin IAM`) و قطع آنی نشست فعال (`Instant Revocation`)
* **Depends On:** `T2.1`
* **Files to Create/Modify:** `backend/app/iam/admin_router.py`, `backend/app/iam/audit.py`, `tests/integration/test_instant_revocation.py`
* **Exact Technical Contract:**
  * اندپوینت‌های `System Admin`: ایجاد کاربر با رمز موقت یک‌بارمصرف تصادفی (`POST /api/v1/admin/users`)، بازنشانی رمز موقت (`POST /api/v1/admin/users/{id}/reset-password`)، تعیین/تغییر نقش و پروژه‌های مجاز و `allowed_domains` (`PUT /api/v1/admin/users/{id}/memberships`)، غیرفعال‌سازی فوری حساب (`POST /api/v1/admin/users/{id}/disable`).
  * در تغییر نقش، لغو عضویت پروژه، بازنشانی رمز یا غیرفعال‌سازی حساب: مقدار `session_epoch` کاربر در `PostgreSQL` افزایش یابد و تمامی کلیدهای نشست کاربر در `Redis` فوراً حذف یا نامعتبر شوند و رویداد بدون هیچ رمز عبوری در `security_audit_logs` ثبت گردد.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_instant_revocation.py -v
  ```
  تست باید یک نشست فعال بسازد، حساب را از طریق ادمین غیرفعال کند و اثبات کند درخواست بعدی با همان کوکی/توکن ظرف کمتر از ۱ ثانیه `401` می‌گیرد.
* **Pitfalls & Guardrails:** عدم اتکا به انقضای `JWT`؛ چک کردن `Redis` + `session_epoch` در هر درخواست اجباری است.

#### `T2.3` — تغییر صریح فضای کاری (`Explicit Workspace Switch`) و گارد قرنطینه پروژه
* **Depends On:** `T2.2`
* **Files to Create/Modify:** `backend/app/projects/workspace_switch.py`, `backend/app/core/dependencies.py`, `tests/integration/test_workspace_isolation.py`
* **Exact Technical Contract:**
  * اندپوینت `POST /api/v1/workspaces/switch` با `project_id`؛ بررسی عضویت فعال در `project_memberships` (`revoked_at IS NULL`)؛ به‌روزرسانی اتمی `active_project_id` در `Redis` و ثبت لاگ تغییر فضا.
  * `Dependency` `require_project_context`: تطبیق `project_code` در `URL` با `active_project_id` نشست در `Redis`؛ هرگونه عدم تطابق یا تلاش برای باز کردن لینک مستقیم پروژه دیگر (چت، دانلود `Artifact`، جست‌وجو، پوشه `Speckle`) باید `403 FORBIDDEN` بدهد.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_workspace_isolation.py -v
  ```
  تست دسترسی کاربر پروژه `proj_01` به فایل/لینک/جست‌وجوی `proj_02` را آزموده و کد `403` را تأیید کند.
* **Pitfalls & Guardrails:** اگر کاربر به هر دو پروژه مجاز باشد ولی `active_project_id` روی `proj_01` باشد، لینک مستقیم `proj_02` همچنان تا پیش از فراخوانی صریح `switch` رد شود تا محتوای دو پروژه تداخل نکنند.

#### `T2.4` — اندپوینت درگاه لبه (`Edge Auth`) برای محافظت از `PBIRS` و `Speckle`
* **Depends On:** `T2.3`
* **Files to Create/Modify:** `backend/app/edge_auth/router.py`, `tests/integration/test_edge_auth.py`
* **Exact Technical Contract:**
  * اندپوینت `GET /internal/auth/verify` ویژه `Caddy forward_auth` / `IIS ARR`؛ بررسی کوکی نشست در `Redis`، بررسی غیرفعال نبودن کاربر، بررسی تطابق مسیر درخواستی (`/reports/{project_code}/...` یا `/speckle/projects/{speckle_id}/...`) با `active_project_id` و بازگرداندن هدرهای امضاشده داخلی `X-BIM-User` (`username` امضاشده با `HMAC-SHA256` و `timestamp` ۶۰ثانیه‌ای با `PBIRS_SSO_SHARED_SECRET`) و `X-BIM-Domains`.
  * اگر نشست لغو شده یا پروژه مجاز نباشد، کد `401`/`403` برگرداند تا درخواست اصلاً به `PBIRS` یا `Speckle` نرسد.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_edge_auth.py -v
  ```
  شبیه‌سازی درخواست مستقیم با لینک گزارش یا استریم `Speckle` از کاربر نامجاز یا کاربر لغوشده و تأیید کد `401`/`403`.
* **Pitfalls & Guardrails:** هدرهای خروجی از سمت کلاینت نباید قابل جعل باشند؛ `Reverse Proxy` باید هر هدر `X-BIM-*` ورودی از کاربر بیرونی را پیش از فراخوانی پاک (`strip`) کند.

#### `T2.5` — ثبت کامل لاگ‌های ممیزی بدون نشت اسرار (`Logging Redaction`)
* **Depends On:** `T2.1`
* **Files to Create/Modify:** `backend/app/core/logging_redact.py`, `tests/unit/test_logging_redaction.py`
* **Exact Technical Contract:** پیاده‌سازی فیلتر ساختاریافته لاگ برای حذف خودکار کلیدهای `API`، توکن‌های `Bearer`، کوکی‌ها و رمزهای عبور و جایگزینی با `[REDACTED]` در تمامی لاگ‌های `FastAPI` و `Celery`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_logging_redaction.py -v
  ```
* **Pitfalls & Guardrails:** بررسی کنید حتی در `exception traceback` نیز متغیرهای حساس چاپ نشوند.

---

### فاز ۳: ورود داده ویندوزی (`SMB`)، اعتبارسنجی نقطه‌ای، `MPXJ`، نگاشت `M:N` و انتشار اتمی

#### `T3.1` — اعتبارسنج نقطه‌ای فایل‌های `Excel/CSV` (`5D`, `Procurement`, `Mapping`)
* **Depends On:** `T1.2`, `T1.5`
* **Files to Create/Modify:** `backend/app/ingestion/validators.py`, `tests/unit/test_excel_validators.py`
* **Exact Technical Contract:**
  * خوانش `cost_5d.xlsx`, `procurement.xlsx`, `mapping_crosswalk.xlsx` (و فایل‌های `CSV` معادل) با `OpenPyXL` (`read_only=True`, `data_only=True`).
  * پیاده‌سازی دقیق قرارداد بخش ۷.۳ وایت‌پیپر `v4.0`: کنترل وجود شیت‌های اجباری، ستون‌های اجباری، نوع عددی معتبر، غیرمنفی بودن احجام، تاریخ برش و نرخ یورو در `Metadata`.
  * هر خطا باید شیء ساختاریافته `{file_name, sheet_name, row_number, column_name, error_code, message_fa}` تولید کند. فایل‌های دارای خطا اجازه عبور به `VALIDATED` ندارند.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_excel_validators.py -v
  ```
  تست با فایل دارای خطای عمدی (مثلاً متن در ستون `qty_4_consultant_appr` در ردیف `14` ستون `G`) باید دقیقاً نام فایل، شیت، ردیف `14` و ستون `G` را برگرداند.
* **Pitfalls & Guardrails:** برای فایل‌های حجیم اکسل از `read_only=True` استفاده کنید تا رم منفجر نشود؛ فرمول‌های حل‌نشده (`None` با `data_only=True`) را به‌عنوان خطای سلول گزارش دهید.

#### `T3.2` — استخراج مستقیم زمان‌بندی `.mpp` با `MPXJ` روی `CPU`
* **Depends On:** `T1.2`, `T1.5`
* **Files to Create/Modify:** `workers/mpp_extractor.py`, `tests/integration/test_mpp_extractor.py`
* **Exact Technical Contract:**
  * راه‌اندازی `JVM` از طریق `JPype1` با فایل `mpxj.jar` آفلاین (قرارگرفته در کانتینر `workers`).
  * استخراج کامل `activity_uid` (`UniqueID`)، `wbs_code`، `task_name`، `calendar_name`، `baseline_start/finish`، `planned_start/finish`، `actual_start/finish`، `total_float_days`، درصدهای پیشرفت و آرایه کامل روابط پیش‌نیازی (`FS/SS/FF/SF` + `Lag`) به `predecessors_json`.
  * محاسبه پرچم `is_critical_verified`: فقط وقتی `TRUE` است که هم `total_float_days <= 0` باشد و هم فعالیت حداقل یک رابطه پیش‌نیاز/پس‌نیاز معتبر در مدل داشته باشد.
  * استخراج/محاسبه توزیع وزن روزانه برنامه/عملکرد به جدول `task_daily_weights`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_mpp_extractor.py -v
  ```
  آزمون با یک فایل واقعی `.mpp` (حاوی `WBS`، روابط `FS+2d`، تقویم و خط مبنا) و تأیید حفظ دقیق مقادیر در `schedule_activities`.
* **Pitfalls & Guardrails:** `JPype` در هر پروسه فقط یک بار `startJVM()` می‌پذیرد؛ از یک `Singleton` در سطح ورکر `Celery` (`--pool=prefork` یا پردازش مجزای زیرپروسه) استفاده کنید تا قفل یا نشت حافظه رخ ندهد.

#### `T3.3` — بارگذار نگاشت متقاطع `M:N` و کنترل یکپارچگی `4D/5D/Procurement`
* **Depends On:** `T3.1`, `T3.2`
* **Files to Create/Modify:** `backend/app/ingestion/mapping_loader.py`, `tests/integration/test_cross_domain_mapping.py`
* **Exact Technical Contract:**
  * بارگذاری شیت‌های `mapping_crosswalk.xlsx` به جداول `bim_4d_links`, `activity_boq_links`, `procurement_activity_links`, `procurement_evidence_links`.
  * هر ارجاع به `activity_uid` یا `revit_element_id` یا `boq_row_code` ناموجود، ردیف را رد یا پرچم `is_verified = FALSE` / `mapping_is_valid = FALSE` ثبت کند و خطای شفاف به اپراتور گزارش دهد.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_cross_domain_mapping.py -v
  ```
  تست نگاشت معتبر و تست نگاشت نامعتبر (شناسه فعالیت یا المان غایب) و تأیید ثبت دقیق پرچم‌های `is_verified` و `mapping_is_valid`.
* **Pitfalls & Guardrails:** مجموع `allocation_ratio` برای یک `boq_row_code` اگر از `1.0001` بیشتر شد به اپراتور هشدار داده‌شود تا دوبارشماری هزینه رخ ندهد.

#### `T3.4` — رصدگر پوشه اشتراکی `SMB` (تشخیص پایان کپی و حذف تکرار `sha256`)
* **Depends On:** `T0.3`, `T3.1`
* **Files to Create/Modify:** `workers/tasks_ingest.py`, `tests/integration/test_smb_polling_watcher.py`
* **Exact Technical Contract:**
  * سرویس زمان‌بندی‌شده (`Celery Beat` هر ۱۰ ثانیه) یا حلقه کنترل‌شده روی `PROJECTS_SMB_MOUNT_PATH/{project_code}/Inbox`:
  * تشخیص پایان کپی: ثبت اندازه فایل و `mtime` در دو اسکن متوالی با فاصله حداقل ۳ ثانیه + تلاش برای بازکردن فایل در حالت غیرمسدودکننده؛ فایل در حال رشد وارد `Staging` نمی‌شود.
  * محاسبه `sha256_hash` و مقایسه با آخرین نسخه سالم: فایل بدون تغییر دوباره پردازش نمی‌شود (تنها ارجاع آن به نسخه جدید منتقل می‌گردد). کنترل سقف حجم ورودی (`5 GB` هر پروژه) و ثبت هشدار در صورت نزدیک شدن به سقف.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_smb_polling_watcher.py -v
  ```
  شبیه‌سازی نوشتن تدریجی یک فایل (فایل نیمه‌کپی‌شده نباید پردازش شود) و تأیید عبور پس از تثبیت اندازه.
* **Pitfalls & Guardrails:** به هیچ وجه از `watchdog`/`inotify` تکی به‌تنهایی برای `SMB` استفاده نکنید؛ حتماً `Polling` با پایداری دو-مرحله‌ای پیاده شود.

#### `T3.5` — چرخه حیات انتشار اتمی، فراخوانی `PBIRS Refresh` و بازگشت نسخه (`Rollback`)
* **Depends On:** `T3.3`, `T3.4`
* **Files to Create/Modify:** `backend/app/ingestion/pbirs_client.py`, `backend/app/ingestion/publisher.py`, `backend/app/ingestion/router.py`, `tests/integration/test_atomic_publish_rollback.py`
* **Exact Technical Contract:**
  * اندپوینت‌های اپراتور: `GET /api/v1/projects/{code}/ingestion/status`, `POST /api/v1/projects/{code}/versions/{vid}/publish`, `POST /api/v1/projects/{code}/versions/{vid}/rollback`.
  * وضعیت‌های نسخه: `STAGING` -> `VALIDATED` -> `PBIRS_REFRESHING` -> `PUBLISHED` (یا `FAILED` / `ROLLED_BACK`).
  * در `publish`: ابتدا همه فایل‌های الزامی دوره بررسی شوند؛ پس از `VALIDATED`، درخواست `POST /api/v2.0/PowerBIReports({id})/Model.Refresh` به `PBIRS REST API` ارسال و تا اتمام `Refresh` پایش شود (در حالت `MOCK_PBI_MODE=true` شبیه‌ساز کنترل‌شده با قابلیت تزریق خطا برای تست).
  * **تضمین اتمی:** تنها در صورت موفقیت قطعی `Refresh`، ستون `core_iam_finops.projects.active_version_id` در یک تراکنش به `version_id` جدید تغییر یابد. در صورت شکست `Refresh` یا خطای داده، `active_version_id` دست‌نخورده بماند و `publish_state = 'FAILED'` شود.
  * در `rollback`: تغییر اتمی `active_version_id` به آخرین نسخه `PUBLISHED` قبلی + دستور بازگردانی/رفرش نسخه در `PBIRS`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_atomic_publish_rollback.py -v
  ```
  آزمون سه سناریو: (۱) فایل معیوب نسخه سالم جاری را تغییر نمی‌دهد، (۲) شکست شبیه‌سازی‌شده `PBIRS Refresh` وضعیت `FAILED` می‌دهد و چت/گزارش همچنان نسخه قبلی را نشان می‌دهند، (۳) `Rollback` فوراً نسخه سالم قبلی را فعال می‌کند.
* **Pitfalls & Guardrails:** گزارش و چت‌بات همیشه فقط `core_iam_finops.projects.active_version_id` را می‌خوانند تا هم‌ترازی ۱۰۰٪ حفظ شود.

#### `T3.6` — ردیابی پیشرفت کارهای پس‌زمینه (`ETA` زنده برای اپراتور و مدیر)
* **Depends On:** `T3.5`
* **Files to Create/Modify:** `backend/app/ingestion/job_progress.py`, `tests/unit/test_job_progress.py`
* **Exact Technical Contract:** ثبت وضعیت پیشرفت (`total_items`, `processed_items`, `pct`, `estimated_remaining_sec`, `current_stage`) در `Redis` با کلید ایزوله به ازای هر پروژه و ارائه از طریق `GET /api/v1/projects/{code}/jobs`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_job_progress.py -v
  ```
* **Pitfalls & Guardrails:** کلیدهای `Redis` پیشرفت کار حتماً با پیشوند `project_id` ذخیره شوند تا نشت وضعیت بین پروژه‌ها رخ ندهد.

---

### فاز ۴: پشته `OCR` فارسی، نمایه‌سازی افزایشی اسناد و `RAG` هیبریدی روی `CPU`

#### `T4.1` — استخراج دولایه `PDF` (`PyMuPDF` + `PaddleOCR ONNX CPU`) و گزارش صفحات ناخوانا
* **Depends On:** `T0.3`, `T1.2`
* **Files to Create/Modify:** `workers/pdf_ocr.py`, `tests/integration/test_persian_ocr.py`
* **Exact Technical Contract:**
  * برای هر صفحه `PDF`: ابتدا استخراج متن بومی با `PyMuPDF`. اگر طول متن استخراج‌شده معتبر (نویسه‌های حروفی/عددی فارسی و انگلیسی) کمتر از ۵۰ کاراکتر باشد، صفحه با رزولوشن `200 DPI` رندر و به `PaddleOCR` (`ONNX Runtime CPU`، مدل‌های آفلاین ذخیره‌شده در ایمیج) ارسال شود.
  * ثبت میانگین اطمینان `OCR` در `document_blobs.ocr_avg_confidence` و افزودن شماره هر صفحه با اطمینان کمتر از `OCR_CONFIDENCE_THRESHOLD` (`0.65`) به آرایه `unreadable_pages`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_persian_ocr.py -v
  ```
  آزمون یک `PDF` ترکیبی شامل صفحه متنی، صفحه اسکن‌شده خوانای فارسی و صفحه مخدوش/تار، و تأیید گزارش شدن دقیق شماره صفحه مخدوش در `unreadable_pages`.
* **Pitfalls & Guardrails:** مدل‌های `PaddleOCR` حتماً هنگام بیلد `Dockerfile` در مسیر محلی کپی شوند؛ هرگز اجازه دانلود خودکار مدل در زمان اجرا را ندهید.

#### `T4.2` — نرمال‌ساز فارسی، چانکر سندمحور و نمایه‌سازی افزایشی `Content-Addressed`
* **Depends On:** `T4.1`
* **Files to Create/Modify:** `backend/app/rag/normalizer_fa.py`, `workers/tasks_ocr_rag.py`, `tests/integration/test_incremental_doc_indexing.py`
* **Exact Technical Contract:**
  * نرمال‌سازی `ی/ک` عربی به فارسی، حذف اعراب، یکسان‌سازی ارقام در کلیدهای جست‌وجو، استانداردسازی `ZWNJ` و استخراج شماره بند/نامه با الگوی منظم.
  * تقسیم‌بندی به چانک‌های `500-800` کاراکتری با حفظ `page_number` و `clause_or_section_ref`.
  * **نمایه‌سازی افزایشی واقعی:** در پردازش نسخه جدید، ابتدا `sha256_hash` فایل در `document_blobs` جست‌وجو شود؛ اگر موجود بود، **هیچ `OCR`، چانکینگ یا `Embedding` مجددی اجرا نشود** و فقط یک ردیف سبک در `version_documents` متصل به همان `doc_blob_id` ساخته شود.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_incremental_doc_indexing.py -v
  ```
  انتشار `v1` با ۳ سند، سپس انتشار `v2` با افزودن ۱ سند جدید و تغییر ندادن ۳ سند قبلی؛ تست اثبات کند شمارنده اجرای `OCR/Embedding` برای ۳ سند قبلی دقیقاً `0` بوده و تعداد رکوردهای `document_chunks` برای آن‌ها دو برابر نشده است.
* **Pitfalls & Guardrails:** نام‌فایل‌های یکسان در پروژه‌های مختلف (`proj_01` و `proj_02`) هرکدام اسکیمای مجزا دارند و نباید با هم تداخل کنند.

#### `T4.3` — موتور بردارسازی آفلاین `ONNX INT8` (`CPU`) و بازیابی هیبریدی `FTS + pgvector + RRF`
* **Depends On:** `T4.2`
* **Files to Create/Modify:** `workers/embedder_onnx.py`, `backend/app/rag/retriever.py`, `tests/integration/test_hybrid_rag_scoped.py`
* **Exact Technical Contract:**
  * بارگذاری مدل کوانتیزه‌شده `ONNX INT8` ۷۶۸بعدی از مسیر آفلاین `EMBEDDING_ONNX_MODEL_PATH` بدون اینترنت.
  * پیاده‌سازی `HybridRetriever.search(schema, version_id, allowed_domains, query_fa, top_k=12)`:
    1. اجرای کوئری `FTS` روی `document_chunks.tsv_persian` مقید به `version_documents.version_id = :vid` و `is_deleted_in_version = FALSE` و اعمال `RLS`.
    2. اجرای کوئری شباهت کسینوسی `pgvector` (`<=>`) روی همان مجموعه مجاز.
    3. ادغام رتبه‌ها با فرمول `Reciprocal Rank Fusion (RRF: 1 / (60 + rank))` و بازگرداندن شواهد با `file_name`, `doc_version_label`, `page_number`, `clause_or_section_ref`, `has_version_conflict`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_hybrid_rag_scoped.py -v
  ```
  آزمون یافتن بند سند با مترادف فارسی (مثلاً جست‌وجوی «میلگرد» در متنی با واژه «آرماتور») و آزمون اینکه اسناد حذف‌شده در `v2` یا اسناد پروژه دیگر هرگز بازگردانده نمی‌شوند.
* **Pitfalls & Guardrails:** در `pgvector` برای `HNSW` اگر `ef_search` پایین باشد همراه با فیلتر `JOIN` ممکن است نتایج کم شود؛ هنگام جست‌وجو `SET LOCAL hnsw.iterative_scan = strict_order` (در `pgvector >= 0.8`) یا دریافت `top_n` بزرگ‌تر پیش از فیلتر را پیاده کنید و با تست تأیید نمایید.

#### `T4.4` — تشخیص خودکار تعارض نسخه‌های اسناد (`Version Conflict Detector`)
* **Depends On:** `T4.2`
* **Files to Create/Modify:** `backend/app/rag/conflict_detector.py`, `tests/unit/test_version_conflict.py`
* **Exact Technical Contract:** هنگام ثبت اسناد در `version_documents`، گروه‌بندی بر اساس `doc_canonical_key` (نرمال‌شده از نام پایه سند بدون برچسب `Rev1/Rev2/اصلاحیه`)؛ اگر در یک نسخه جاری همزمان دو ویرایش متفاوت (`sha256_hash` یا `doc_version_label` متفاوت) از یک سند یا یک نامه اصلاحی با تاریخ جدیدتر در کنار نسخه قبلی وجود داشته باشد، ستون `has_version_conflict = TRUE` و شرح فارسی در `conflict_summary_fa` ثبت شود.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_version_conflict.py -v
  ```
  بارگذاری `Contract_Rev1.pdf` و `Contract_Rev2.pdf` در یک پروژه و تأیید فعال شدن `has_version_conflict = TRUE` همراه با ذکر هر دو نسخه در خلاصه.
* **Pitfalls & Guardrails:** هرگز تعارض را خودسرانه «حل» یا یک نسخه را بی‌اطلاع حذف نکنید؛ کارفرما صراحتاً خواستار **اعلام تعارض نسخه‌ها** است.

---

### فاز ۵: موتور `Flux v0.7.0`، آداپتور `API` ایرانی، بودجه `FinOps` و مسیریاب `SLA`

#### `T5.1` — یکپارچه‌سازی ماژول‌های بومی‌شده `Flux v0.7.0` (`flux_core/`)
* **Depends On:** `T0.2`, `T4.3`
* **Files to Create/Modify:** `flux_core/retrieval.py`, `flux_core/sources.py`, `flux_core/workspace.py`, `flux_core/repomap.py`, `flux_core/surgical.py`, `flux_core/plan_act.py`, `flux_core/sentinel.py`, `flux_core/context.py`, `flux_core/budget.py`, `flux_core/tokenizer_cache/`, `docs/ThirdPartyNotices.txt`, `tests/unit/test_flux_core.py`
* **Exact Technical Contract:**
  * پیاده‌سازی دقیق ماژول‌های مندرج در جدول ۹.۱ وایت‌پیپر `v4.0` تحت مجوز `Apache-2.0` با فایل `ThirdPartyNotices.txt`؛
  * کش آفلاین `tiktoken` (`o200k_base`) در `flux_core/tokenizer_cache/` بدون هیچ درخواست `HTTPS` به `openaipublic.blob.core.windows.net`؛
  * `resolve_jailed_path(project_root, target_path)` با جلوگیری قطعی از `Path Traversal` (`..` و `symlink` به بیرون از پوشه پروژه)؛
  * `clean_text` برای حذف الگوهای کلید خصوصی، رمز و `JWT` پیش از خروج متن به `LLM`؛
  * `repomap.py`: تولید گراف متنی فشرده ارتباطی (`PageRank` روی گراف `Schedule <-> BIM Element <-> 5D BoQ <-> Procurement <-> Doc`) با سقف بودجه توکن قابل تنظیم؛
  * `surgical.py`: اعمال پچ‌های `SEARCH/REPLACE` در قالب `<flux-edit>` برای ویرایش پیش‌نویس‌ها با اعتبارسنجی دقیق تطابق تک‌به-تک بلوک `SEARCH`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_flux_core.py -v
  ```
  آزمون عدم اتصال به اینترنت در شمارش توکن، مسدود شدن `../etc/passwd` در `resolve_jailed_path`، حذف کلید `sk-...` در `clean_text` و اعمال جراحی `<flux-edit>`.
* **Pitfalls & Guardrails:** هیچ بخشی از `laya_decision.py` (`CUDA`)، `web_session.py` یا `google_tools.py` نباید وارد `flux_core/` شود.

#### `T5.2` — آداپتور مستقل ارائه‌دهنده `API` ایرانی + مدیریت رمزنگاری‌شده از پنل ادمین
* **Depends On:** `T1.1`, `T2.2`, `T5.1`
* **Files to Create/Modify:** `backend/app/llm/adapter.py`, `backend/app/finops/provider_admin_router.py`, `tests/integration/test_llm_provider_switch.py`
* **Exact Technical Contract:**
  * لایه انتزاعی `IranianLLMClient` سازگار با استاندارد `OpenAI-compatible` (`/chat/completions` با پشتیبانی استریم `SSE` و `Tool Calling`)؛ خوانش `base_url`, `fast_model_name`, `primary_model_name`, `tokenizer_calibration` و رمزگشایی `encrypted_api_key` از `core_iam_finops.llm_providers`.
  * اندپوینت‌های ادمین برای افزودن/ویرایش/تغییر ارائه‌دهنده فعال (`PUT /api/v1/admin/llm-providers/{code}/activate`) و تست اتصال زنده، بدون نمایش کلید ذخیره شده در پاسخ `GET` و بدون تغییر سورس.
  * **پایداری آفلاین:** در صورت خطای شبکه، تایم‌اوت یا قطع دستی `API`، برگرداندن خطای تمیز `LLM_PROVIDER_UNAVAILABLE` به چت‌بات بدون ایجاد اختلال در سایر مسیرهای سیستم.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_llm_provider_switch.py -v
  ```
  تست تغییر از یک ارائه‌دهنده ماک به ارائه‌دهنده دوم در زمان اجرا، و تست قطع کامل سرویس `LLM` و تأیید سالم ماندن پورتال، ورود فایل و بازخوانی `Artifact`ها.
* **Pitfalls & Guardrails:** تایم‌اوت اتصال و خوانش (`connect=5s, read=25s`) را صریح تنظیم کنید تا رشته پردازشی سرور قفل نشود.

#### `T5.3` — دفتر کل بودجه دوره‌ای (`SharedBudget` در `PostgreSQL`) و مدیریت `HELD_UNKNOWN`
* **Depends On:** `T1.1`, `T5.2`
* **Files to Create/Modify:** `backend/app/finops/budget_ledger.py`, `tests/integration/test_budget_ledger_isolation.py`
* **Exact Technical Contract:**
  * پیاده‌سازی سه عملیات اتمی روی `core_iam_finops.flux_project_budgets` با قفل سطر (`SELECT ... FOR UPDATE`):
    1. `reserve_call(project_id, period_key, estimated_max_micros)`: اگر `spent + reserved + unknown + estimated_max > cap` باشد، رزرو رد و خطای `PROJECT_BUDGET_EXCEEDED` برگردانده شود؛ در غیر این صورت `reserved_micros += estimated_max_micros` و ایجاد ردیف `flux_call_receipts` با وضعیت `RESERVED`.
    2. `settle_call(receipt_id, provider_in_tokens, provider_out_tokens, ttft_ms, total_latency_ms)`: انتقال اتمی از `reserved_micros` به `spent_micros` بر پایه `Snapshot` تعرفه و ثبت وضعیت `SETTLED`.
    3. `mark_unknown(receipt_id)`: در صورت قطع شبکه بدون رسید مصرف، انتقال رزرو از `reserved_micros` به `unknown_micros` و ثبت وضعیت `HELD_UNKNOWN` (تا هرگز سقف بودجه دور زده نشود و مصرف نامعلوم به‌عنوان صفر فرض نگردد).
  * ثبت `ZERO_CALL` برای بازخوانی هر `Artifact` ذخیره‌شده با `provider_input_tokens = NULL` و `saved_artifact_tokens > 0`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_budget_ledger_isolation.py -v
  ```
  شبیه‌سازی رسیدن `proj_01` به سقف بودجه و تأیید اینکه: (۱) درخواست جدید `proj_01` متوقف می‌شود، (۲) بازخوانی نمودار ذخیره‌شده `proj_01` همچنان کار می‌کند، (۳) مصرف و دسترسی `proj_02` هیچ اختلالی نمی‌بیند، (۴) در قطع شبکه مبلغ در `unknown_micros` قفل می‌ماند.
* **Pitfalls & Guardrails:** محاسبات مالی فقط با اعداد صحیح `int` (`micros`) انجام شود.

#### `T5.4` — مسیریاب قطعی پیش از فراخوانی (`Intent Router`) و کالیبراسیون توکنایزر
* **Depends On:** `T5.1`, `T5.2`
* **Files to Create/Modify:** `backend/app/llm/intent_router.py`, `backend/app/finops/calibration.py`, `tests/unit/test_intent_router_and_calibration.py`
* **Exact Technical Contract:**
  * طبقه‌بندی قطعی درخواست کاربر (بر پایه کلمات کلیدی مهندسی، الگوی درخواست نمودار/اکسل، حالت ویرایش پیش‌نویس و ساختار چندحوزه‌ای) بدون صرف توکن `LLM` به ۴ کلاس بخش ۹.۴: `NUMERIC_4D_5D`, `DOC_RAG`, `HYBRID_ACCEPTANCE`, `SURGICAL_DRAFT`.
  * مسیریاب: کلاس `NUMERIC_4D_5D` و `SURGICAL_DRAFT` به `fast_model_name`؛ کلاس `HYBRID_ACCEPTANCE` مستقیماً به `primary_model_name` برای حفظ `SLA` زمانی بدون تأخیر ارتقای دوپله‌ای؛
  * کالیبراسیون توکن: اعمال `tokenizer_calibration` روی شمارش `tiktoken` محلی و برچسب‌گذاری صریح `estimated_local_tiktoken` در مقایسه با `provider_actual_receipt`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_intent_router_and_calibration.py -v
  ```
* **Pitfalls & Guardrails:** پرسش‌های دارای همزمان نشانگر زمان‌بندی/تأخیر + خرید/تدارکات + سند/قرارداد باید مستقیم به `HYBRID_ACCEPTANCE` بروند.

#### `T5.5` — سرویس گزارش `FinOps` و خروجی `Excel/CSV` به تفکیک پروژه
* **Depends On:** `T5.3`, `T5.4`
* **Files to Create/Modify:** `backend/app/finops/router.py`, `backend/app/finops/export_xlsx.py`, `tests/integration/test_finops_reporting.py`
* **Exact Technical Contract:**
  * اندپوینت‌های `GET /api/v1/admin/finops/summary?project_id=&period_key=`, `PUT /api/v1/admin/finops/budget`, `GET /api/v1/admin/finops/export?format=xlsx|csv`.
  * پیاده‌سازی دقیق ۳ فرمول بخش ۹.۲ وایت‌پیپر `v4.0`: تفکیک صریح `SETTLED` (قطعی) از `HELD_UNKNOWN` (ستون مجزای «تراکنش‌های نامعلوم» خارج از صورت و مخرج فرمول درصد کاهش)، نمایش تعداد فراخوانی‌های `CHAT`، `PAID_INDEXING`، `RETRY_ESCALATION` و `ZERO_TOKEN_ARTIFACT_OPEN`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_finops_reporting.py -v
  ```
  بررسی دستی ریاضی با `Python` (تطبیق دقیق فرمول‌های بخش ۹.۲ با خروجی `JSON` و فایل `.xlsx` دانلودی).
* **Pitfalls & Guardrails:** اگر `API` ارائه توکن نداده یا وضعیت `HELD_UNKNOWN` است، هرگز در گزارش عبارت «مصرف قطعی: ۰» ننویسید؛ ستون `held_unknown` را مجزا گزارش دهید.

---

### فاز ۶: موتور کوئری `4D/5D`، نگهبان واحدها، نمودار/اکسل `۰-توکن` و دستیار سه‌بخشی

#### `T6.1` — مجموعه ابزارهای `SQL` فقط‌خواندنی `4D`، `5D`، خرید و `CASH FLOW-STR`
* **Depends On:** `T1.4`, `T3.5`
* **Files to Create/Modify:** `backend/app/analytics/sql_tools.py`, `tests/integration/test_sql_tools_parity.py`
* **Exact Technical Contract:**
  * پیاده‌سازی ابزارهای کوئری پارامتریک و کاملاً فقط‌خواندنی برای استفاده `LLM Tool Call` (بدون امکان ارسال رشته خام `SQL` توسط مدل):
    1. `get_cashflow_str_summary(euro_rate_ktmn, discipline, start_date, end_date, cat03, cat04)` متصل به `fn_cashflow_str_summary`؛
    2. `get_4d_delayed_activities(cutoff_date, cat04, critical_only)`؛
    3. `get_5d_cost_ledger(boq_filter, cat04)` با بازگرداندن هر ۵ لایه (`qty_1_model_bim` تا `qty_5_paid_settled` + `payment_status_fa` + `source_file_sheet_row`)؛
    4. `get_procurement_acceptance_chain()` اجرای joinهای کنترل‌شده از `schedule_activities` -> `procurement_activity_links` -> `procurement_items` -> `activity_boq_links` -> `bim_5d_cost_ledger` -> `procurement_evidence_links` -> `version_documents`، با علامت‌گذاری صریح `unverified_reason = 'تأیید نشده'` برای هر حلقه‌ای که `is_verified = FALSE` یا فاقد پیوند/شاهد است.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_sql_tools_parity.py -v
  ```
  راستی‌آزمایی عددی با مقایسه مستقیم خروجی `fn_cashflow_str_summary` با فرمول مرجع `DAX` صفحه `CASH FLOW-STR` و آزمون عدم دوبارشماری در زنجیره `M:N`.
* **Pitfalls & Guardrails:** به `LLM` فقط لیست `enum` ابزارها و پارامترهای مجاز داده شود؛ هیچ ابزار `execute_raw_sql` نسازید.

#### `T6.2` — نگهبان مهندسی داده (`Unit Guard` و کنترل تاریخ برش)
* **Depends On:** `T6.1`
* **Files to Create/Modify:** `backend/app/analytics/unit_guard.py`, `tests/unit/test_unit_guard.py`
* **Exact Technical Contract:** بررسی همگنی واحد (`cat06_unit` / `unit_name`) در داده‌های انتخاب‌شده برای تجمیع یا رسم نمودار؛ در صورت وجود بیش از یک واحد فیزیکی ناهمگن (مانند `kg` و `m3` بدون هم‌ارز پولی)، جلوگیری از جمع‌زدن و تفکیک بر اساس واحد یا الزام استفاده از ارزش ریالی/یورویی؛ کنترل صریح تطابق `cutoff_date` و نمایش هشدار در صورت درخواست تاریخ خارج از نسخه جاری.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/unit/test_unit_guard.py -v
  ```
  آزمون ترکیب ردیف‌های «تن» و «مترمکعب» و تأیید مسدود شدن جمع عددی ناهمگن توسط `Unit Guard`.
* **Pitfalls & Guardrails:** یکسان‌سازی نام واحدهای فارسی مترادف (مثلاً `متر مکعب` و `مترمکعب` و `m3`) پیش از چک ناهمگنی انجام شود.

#### `T6.3` — موتور رندر سرورساید نمودار (`ECharts SSR + Sharp`) و اکسل (`OpenPyXL`)
* **Depends On:** `T0.3`, `T6.2`
* **Files to Create/Modify:** `workers/chart_renderer/render.mjs`, `backend/app/analytics/chart_bridge.py`, `workers/excel_renderer.py`, `tests/integration/test_chart_and_excel_render.py`
* **Exact Technical Contract:**
  * پشتیبانی از ۶ قالب تخصصی وایت‌پیپر: `S_CURVE`, `BIM_5D_FIVE_LAYER`, `DELAY_MINI_GANTT`, `BUDGET_WATERFALL`, `PARETO`, `DUAL_AXIS_CASHFLOW` همراه با `Auto Top-N` (تجمیع ردیف‌های خرد در «سایر» برای خوانایی پنل ۱/۳).
  * `render.mjs`: دریافت فقط `JSON` داده‌های محاسبه‌شده از `PostgreSQL` + مشخصات قالب؛ رندر `SVG` با `Apache ECharts`، تزریق فونت محلی `Vazirmatn` و راست‌به‌چپ فارسی، افزودن فوتر متادیتای اجباری (**نسخه داده، تاریخ برش، نرخ یورو/فیلترها و منبع**)، و تبدیل با `Sharp` به تصویر باکیفیت `PNG`.
  * `excel_renderer.py`: ساخت فایل `.xlsx` سه‌شیتی شامل (۱) شیت داده معتبر، (۲) نمودار بومی اکسل متصل به همان شیت، (۳) شیت «شناسنامه مرجع» حاوی نسخه داده، تاریخ برش، فیلترها و نام فایل‌های مبدأ؛ هر دو فایل داخل پوشه حصارشده پروژه (`resolve_jailed_path`) ذخیره شوند.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_chart_and_excel_render.py -v
  ```
  تأیید تولید فایل واقعی `PNG` (دارای بایت هدر معتبر و ابعاد استاندارد) و فایل واقعی `.xlsx` دارای ۳ شیت و `BarChart/LineChart` در ساختار `openpyxl` بدون هیچ خطای فونت یا راست‌به‌چپ.
* **Pitfalls & Guardrails:** هیچ عدد تولیدشده توسط `LLM` به `render.mjs` یا `excel_renderer.py` ارسال نشود.

#### `T6.4` — مخزن `Artifact Store` با بازخوانی ۰-توکن و دانلود امن
* **Depends On:** `T2.3`, `T6.3`
* **Files to Create/Modify:** `backend/app/analytics/artifact_store.py`, `backend/app/analytics/router.py`, `tests/integration/test_artifact_zero_token.py`
* **Exact Technical Contract:**
  * ذخیره خودکار هر نمودار/اکسل/پیش‌نویس در جدول `saved_artifacts` پروژه.
  * اندپوینت‌های `GET /api/v1/projects/{code}/artifacts`, `GET /api/v1/projects/{code}/artifacts/{id}`, `GET /api/v1/projects/{code}/artifacts/{id}/download?type=png|xlsx`: بازخوانی مستقیم از دیتابیس و دیسک با `resolve_jailed_path`، ثبت رکورد `ZERO_TOKEN_ARTIFACT_OPEN` در `flux_call_receipts` و **صفر فراخوانی به `LLM`**.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_artifact_zero_token.py -v
  ```
  آزمون بازکردن مجدد `Artifact` و دانلود `PNG/XLSX` در حالی که سرور ماک `LLM` شمارنده فراخوانی‌اش صفر می‌ماند و در `flux_call_receipts` رکورد `ZERO_CALL` ثبت می‌شود.
* **Pitfalls & Guardrails:** رعایت `RLS` روی `saved_artifacts` تا کاربر `Viewer` نتواند `Artifact` حوزه مالی غیرمجاز را دانلود کند.

#### `T6.5` — ارکستراتور پاسخ سه‌بخشی و سؤال مرجع پذیرش
* **Depends On:** `T4.3`, `T4.4`, `T5.4`, `T6.4`
* **Files to Create/Modify:** `backend/app/llm/orchestrator.py`, `backend/app/llm/tool_runner.py`, `tests/integration/test_acceptance_reference_question.py`
* **Exact Technical Contract:**
  * ساختار خروجی دستیار به‌صورت `JSON` استاندارد برای رندر بصری سه‌تکه در `UI` و ذخیره در `chat_messages`:
    1. `calculated_numbers`: جدول/مقادیر دقیق از `SQL Tools` + برچسب نسخه و تاریخ برش؛
    2. `document_evidence`: نقل‌قول و ارجاع دقیق (`file_name`, `doc_version_label`, `page_number`, `clause_or_section_ref`, `has_version_conflict`)؛
    3. `analytical_summary_or_draft`: تحلیل مهندسی یا متن پیش‌نویس همراه با لیست صریح موارد **`تأیید نشده`**.
  * پیاده‌سازی `ContextSentinel` و `admit_context` + `build_pack` + `repomap` برای بسته‌بندی حداقلی کانتکست پیش از ارسال به `API` ایرانی.
  * اجبار در سؤال مرجع پذیرش: اگر `procurement_activity_links.is_verified = FALSE` یا `procurement_evidence_links` وجود نداشته باشد، ارکستراتور در لایه سرور عبارت **`تأیید نشده`** را در همان بخش قفل می‌کند تا `LLM` نتواند رابطه علّی جعلی بسازد.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_acceptance_reference_question.py -v
  ```
  اجرای دقیق متن سؤال مرجع پذیرش کارفرما روی دیتاست تست شامل دو حالت: (الف) زنجیره کامل با مدرک و تولید پیش‌نویس خرید، (ب) زنجیره دارای نام‌مشابه ولی بدون نگاشت رسمی، و تأیید عبارت `تأیید نشده` در خروجی.
* **Pitfalls & Guardrails:** هیچ ابزار ثبت یا ارسال خودکار درخواست خرید یا نامه در `tool_runner.py` تعریف نشود (`Plan/Act` فقط‌خواندنی و تولید پیش‌نویس).

#### `T6.6` — موتور تولید و ویرایش جراحی پیش‌نویس‌ها (`<flux-edit>`)
* **Depends On:** `T5.1`, `T6.5`
* **Files to Create/Modify:** `backend/app/llm/draft_service.py`, `tests/integration/test_surgical_draft_edit.py`
* **Exact Technical Contract:**
  * تولید پیش‌نویس درخواست خرید (شامل جدول اقلام، کد فعالیت، شاهد سندی، و بخش اجباری **«اطلاعات ناقص نیازمند تکمیل»** از `missing_pr_fields`) و پیش‌نویس مکاتبات اداری (با تذکر «جهت بررسی و تأیید انسانی؛ فاقد اعتبار حقوقی خودکار»).
  * اندپوینت `POST /api/v1/projects/{code}/artifacts/{id}/surgical-edit`: دریافت دستور اصلاح مدیر (مثلاً «فقط تاریخ تحویل را به ۳۰ آذر تغییر بده»)، ارسال بلوک محدود پیش‌نویس به `LLM` با دستور خروجی `<flux-edit>` (`SEARCH/REPLACE`)، اعمال جراحی در سرور، ذخیره نسخه جدید پیش‌نویس و ثبت صرفه‌جویی توکن خروجی در `flux_call_receipts`.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_surgical_draft_edit.py -v
  ```
  تست تغییر ۱ بند در پیش‌نویس ۱۰۰۰کلمه‌ای و تأیید اینکه خروجی `LLM` فقط بلوک پچ کوچک بوده و مابقی سند بدون تغییر حفظ شده است.
* **Pitfalls & Guardrails:** اگر بلوک `SEARCH` با متن فعلی منطبق نشد، حداکثر ۱ بار خطای فشرده برگردانده شود و در صورت شکست مجدد، تغییر بدون خراب کردن متن قبلی رد شود.

---

### فاز ۷: رابط کاربری پورتال وب (`Next.js` RTL) شامل تب راهبری و عیب‌یابی وب

#### `T7.1` — پوسته فارسی `RTL` پورتال، ورود و اجبار تغییر رمز موقت
* **Depends On:** `T0.3`, `T2.1`
* **Files to Create/Modify:** `portal/src/app/layout.tsx`, `portal/src/app/login/page.tsx`, `portal/src/app/change-password/page.tsx`, `portal/src/lib/api-client.ts`, `portal/public/fonts/`
* **Exact Technical Contract:** چیدمان کامل `dir="rtl"` و `lang="fa"`، فونت کاملاً آفلاین `Vazirmatn`، صفحه ورود امن، هدایت اجباری به `/change-password` در صورت `must_change_password = true`، مدیریت خطاهای `401/403` و هدایت خودکار به صفحه ورود در صورت لغو آنی نشست.
* **Verification Command & Expected Output:**
  ```bash
  npm --prefix portal run build
  ```
  بیلد موفق تولیدی `Next.js` بدون خطای تایپ‌اسکریپت و بدون درخواست فونت به `CDN` خارجی.
* **Pitfalls & Guardrails:** از هیچ `CDN` خارجی برای فونت یا آیکون استفاده نشود.

#### `T7.2` — فضای کاری دوتایی (`۲/۳` گزارش `Power BI` + `۱/۳` دستیار فارسی) و تغییر صریح پروژه
* **Depends On:** `T2.3`, `T7.1`
* **Files to Create/Modify:** `portal/src/app/workspace/[projectCode]/page.tsx`, `portal/src/components/SplitViewport.tsx`, `portal/src/components/PbirsIframe.tsx`, `portal/src/components/WorkspaceSwitcher.tsx`
* **Exact Technical Contract:**
  * در نمای دسکتاپ: نوار بالایی حاوی نام پروژه فعال، نسخه داده جاری و تاریخ برش، منوی `WorkspaceSwitcher` (فراخوانی `POST /api/v1/workspaces/switch` و پاک‌سازی وضعیت چت هنگام جابه‌جایی پروژه).
  * بخش سمت راست/چپ قابل تنظیم با نسبت پیش‌فرض **۶۶٪ (`۲/۳`)** برای `PbirsIframe` (`src="/reports/{projectCode}/...?rs:embed=true"` یا شبیه‌ساز `MOCK_PBI_MODE=true` در توسعه روی مک) و **۳۴٪ (`۱/۳`)** برای پنل دستیار فارسی همان پروژه.
* **Verification Command & Expected Output:**
  ```bash
  npm --prefix portal run build && npm --prefix portal run lint
  ```
* **Pitfalls & Guardrails:** هنگام تغییر `active_project_id` هیچ پیام یا استیت چت پروژه قبلی نباید در `DOM` باقی بماند.

#### `T7.3` — پنل چت سه‌بخشی، مودال نمودار، جدول داده، دانلود اکسل و ویرایشگر جراحی
* **Depends On:** `T6.5`, `T6.6`, `T7.2`
* **Files to Create/Modify:** `portal/src/components/AssistantPanel.tsx`, `portal/src/components/StructuredAnswerCard.tsx`, `portal/src/components/ChartModal.tsx`, `portal/src/components/SurgicalDraftEditor.tsx`
* **Exact Technical Contract:**
  * رندر متمایز هر پاسخ در سه کارت رنگی/بصری مشخص: (۱) **عدد محاسبه‌شده**، (۲) **شاهد و نقل‌قول سندی** (با نشانگر هشدار در صورت `has_version_conflict`)، (۳) **برداشت تحلیلی / موارد تأیید نشده**.
  * نمایش نمودار تعاملی `ECharts` درون پنل چت همراه با دکمه‌های: **سوئیچ جدول داده**، **بزرگ‌نمایی تمام‌صفحه (`Modal`)**، **دانلود `PNG`** و **دانلود `Excel`** (هر دو از اندپوینت ۰-توکن `Artifact Store`).
  * ویرایشگر پیش‌نویس خرید/مکاتبه با دکمه «اصلاح جراحی با دستیار» و نمایش برجسته `missing_pr_fields` (بدون دکمه ارسال خودکار).
* **Verification Command & Expected Output:**
  ```bash
  npm --prefix portal run build
  ```
* **Pitfalls & Guardrails:** باز کردن تاریخچه چت و کلیک روی نمودار/اکسل ذخیره‌شده قبلی باید بدون ارسال درخواست جدید به چت انجام شود.

#### `T7.4` — کنسول اپراتور پروژه (وضعیت ورود فایل، خطاهای دقیق، `OCR` و `Publish/Rollback`)
* **Depends On:** `T3.5`, `T3.6`, `T7.1`
* **Files to Create/Modify:** `portal/src/app/operator/[projectCode]/page.tsx`, `portal/src/components/IngestionErrorsTable.tsx`
* **Exact Technical Contract:** نمایش لحظه‌ای فایل‌های شناسایی‌شده در `Inbox`، نوار پیشرفت صف پس‌زمینه (`ETA`)، جدول خطاهای اعتبارسنجی با ستون‌های دقیق `نام فایل | شیت | ردیف | ستون | شرح خطا`، فهرست دقیق **«صفحات ناخوانای `OCR`»** برای هر `PDF` اسکن‌شده، وضعیت `PBIRS Refresh`، دکمه **«انتشار نسخه جدید»** و دکمه **«بازگشت به آخرین نسخه سالم (`Rollback`)»**.
* **Verification Command & Expected Output:**
  ```bash
  npm --prefix portal run build
  ```
* **Pitfalls & Guardrails:** دکمه انتشار در زمان وجود خطای اعتبارسنجی غیرفعال (`disabled`) باشد.

#### `T7.5` — پنل مدیریت مرکزی (`IAM`، تنظیمات `API` ایرانی و داشبورد `FinOps`)
* **Depends On:** `T2.2`, `T5.2`, `T5.5`, `T7.1`
* **Files to Create/Modify:** `portal/src/app/admin/page.tsx`, `portal/src/components/AdminIamTab.tsx`, `portal/src/components/AdminProvidersTab.tsx`, `portal/src/components/AdminFinOpsTab.tsx`
* **Exact Technical Contract:**
  * تب `IAM`: ساخت کاربر، نمایش یک‌بارمصرف رمز موقت در مودال کپی (و غیرقابل بازیابی پس از بستن)، بازنشانی رمز، اختصاص پروژه/نقش/حوزه `Viewer` و غیرفعال‌سازی فوری.
  * تب `API ایرانی`: افزودن/ویرایش/تغییر ارائه‌دهنده فعال و تست اتصال زنده بدون نمایش کلیدهای قبلی.
  * تب `FinOps`: بازسازی کامل نمای بخش ۹.۳ وایت‌پیپر `v4.0` با برچسب‌های روشن **«قطعی - رسید `API`»**، **«برآوردی - `tiktoken` کالیبره‌شده»**، نمایش ستون مجزای **«رزرو نامعلوم شبکه»**، تنظیم سقف دوره‌ای هر پروژه و دکمه دانلود `Excel/CSV`.
* **Verification Command & Expected Output:**
  ```bash
  npm --prefix portal run build
  ```
* **Pitfalls & Guardrails:** مودال نمایش رمز موقت باید فقط یک بار در پاسخ ساخت/بازنشانی نمایش داده شود و در وضعیت `state` مرورگر کش نگردد.

#### `T7.6` — تب عملیات وب و بسته عیب‌یابی سانسورشده درون پنل ادمین (جایگزین اپلیکیشن دسکتاپ)
* **Depends On:** `T2.5`, `T7.5`
* **Files to Create/Modify:** `backend/app/ops/router.py`, `portal/src/components/AdminOpsTab.tsx`, `tests/integration/test_ops_diagnostics_redaction.py`
* **Exact Technical Contract:**
  * اندپوینت‌های `System Admin`: `GET /api/v1/admin/ops/health` (وضعیت زنده کانتینرها/دیتابیس/`Redis`/`PBIRS`/`Speckle` و مصرف دیسک ۱۰ پروژه)، `POST /api/v1/admin/ops/backup-trigger` (فراخوانی بکاپ منطقی به مسیر `Backups`)، `GET /api/v1/admin/ops/diagnostics-bundle` (تولید فایل `ZIP` شامل لاگ خطاها و متریک‌ها با سانسور خودکار تمامی کلیدها، توکن‌ها، نام فایل‌ها و محتوای اسناد/چت‌ها با `[REDACTED]`).
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_ops_diagnostics_redaction.py -v
  ```
  آزمون تزریق یک توکن مصنوعی و یک متن سند فارسی در لاگ/خطا و تأیید اینکه در خروجی `diagnostics-bundle` هیچ اثری از آن‌ها نیست و `[REDACTED]` جایگزین شده است.
* **Pitfalls & Guardrails:** هیچ متن خام سند یا پیام چت کاربر نباید در بسته عیب‌یابی باقی بماند؛ فقط خطاهای سیستم و متریک‌های فنی پس از فیلتر سانسور خروجی داده شوند.

---

### فاز ۸: بومی‌سازی `.pbix`، `Self-Hosted Speckle` و `PBIRS SSO`

#### `T8.1` — استقرار `Self-Hosted Speckle` و مسدودسازی کامل تله‌متری بیرونی
* **Depends On:** `T0.3`, `T2.4`
* **Files to Create/Modify:** `infra/docker-compose.speckle.yml`, `pbirs_sso/Caddyfile.template`, `tests/integration/test_speckle_airgap.py`
* **Exact Technical Contract:** تعریف پشته سبک داخلی `Speckle Server` (با ذخیره‌سازی آبجکت‌ها روی ولوم بومی لینوکس، نه `SMB`)، اتصال مسیر `/speckle/*` به `Edge Auth` (`/internal/auth/verify`) و تنظیم هدرهای `Content-Security-Policy` و قوانین مسدودسازی در `Reverse Proxy` تا هیچ درخواستی به `bim2bi.ir`، `analytics.speckle.systems` یا `releases.speckle.dev` خارج نشود.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/integration/test_speckle_airgap.py -v
  ```
* **Pitfalls & Guardrails:** ساخت توکن پروژه اختصاصی `Speckle` به‌ازای هر پروژه در شبکه داخلی و عدم اشتراک توکن بین پروژه‌ها.

#### `T8.2` — پیاده‌سازی افزونه احراز هویت سفارشی `PBIRS` (`IAuthenticationExtension2`)
* **Depends On:** `T2.4`
* **Files to Create/Modify:** `pbirs_sso/BimPortalCustomAuth/CustomAuthExtension.cs`, `pbirs_sso/BimPortalCustomAuth/BimPortalCustomAuth.csproj`, `pbirs_sso/rsreportserver.config.template`, `pbirs_sso/README_BUILD.md`
* **Exact Technical Contract:**
  * پیاده‌سازی `IAuthenticationExtension2` در `C# (.NET Framework 4.8)` با متد `GetUserInfo(IRSRequestContext requestContext, out IIdentity userIdentity, out IntPtr userId)` که هدرهای امضاشده `X-BIM-User` و `X-BIM-Ts` و `X-BIM-Sig` تزریق‌شده توسط `Reverse Proxy` (پس از عبور از `/internal/auth/verify`) را با `PBIRS_SSO_SHARED_SECRET` اعتبارسنجی کرده و هویت کاربر را به `PBIRS` و `USERNAME()` در `DAX` تحویل دهد.
  * تنظیم الگوی `rsreportserver.config` و `web.config` برای فعال‌سازی `Custom authentication` و حذف چالش لاگین ویندوز.
* **Verification Command & Expected Output:**
  بررسی کامپایل با `dotnet build` / `msbuild` (در محیط بیلد دات‌نت / ماشین مجازی ویندوز) + یونیت‌تست منطق اعتبارسنجی امضای `HMAC` و انقضای ۶۰ثانیه‌ای.
* **Pitfalls & Guardrails:** بدون حضور لایه `Edge Auth` در `Reverse Proxy`، `PBIRS` نمی‌تواند نشست کاربر لغوشده را آنی قطع کند؛ پس معماری دو-تکه (`Edge Auth` + `IAuthenticationExtension2`) غیرقابل تفکیک است.

#### `T8.3` — پیکربندی `Reverse Proxy` (`Caddy` / `IIS ARR`) برای `HTTPS` و `iframe` بدون خطای `SameSite`
* **Depends On:** `T8.1`, `T8.2`
* **Files to Create/Modify:** `pbirs_sso/Caddyfile.template`, `pbirs_sso/iis_arr_web.config.template`
* **Exact Technical Contract:** سرویس‌دهی پورتال (`/`)، `API` (`/api/*`)، `PBIRS` (`/reports/*`, `/reportserver/*`) و `Speckle` (`/speckle/*`) همگی زیر یک دامنه و پورت واحد `443` (`HTTPS`) تا کوکی‌های احراز هویت `First-Party` بمانند و توسط سیاست `Third-Party Cookie Blocking` مرورگرهای مدرن در `iframe` مسدود نشوند؛ تزریق هدرهای `X-Frame-Options: SAMEORIGIN` و `Content-Security-Policy: frame-ancestors 'self'`.
* **Verification Command & Expected Output:**
  ```bash
  caddy validate --config pbirs_sso/Caddyfile.template
  ```
  یا اعتبارسنجی ساختاری با ابزار کانتینر `caddy`.
* **Pitfalls & Guardrails:** هدرهای `X-BIM-*` ورودی از سمت مرورگر کاربر باید پیش از `Edge Auth` حذف (`strip`) شوند تا امکان جعل هویت وجود نداشته باشد.

#### `T8.4` — راهنمای فنی و چک‌لیست تبدیل فایل واقعی `.pbix` کارفرما به نسخه سازگار `PBIRS`
* **Depends On:** `T0.4`, `T8.1`
* **Files to Create/Modify:** `docs/pbix_remediation_guide.md`
* **Exact Technical Contract:** دستورالعمل گام‌به‌گام تبدیل فایل [-3338294583669416189_153348618016370.pbix](file:///Users/dazzle/Desktop/Nejati/-3338294583669416189_153348618016370.pbix) در `Power BI Desktop (Optimized for Report Server)` شامل: (۱) بازسازی صفحات و ویژوال `cardVisual` به کارت استاندارد سازگار با `PBIRS`، (۲) جایگزینی منبع داده `Import` به ویوها/جداول اسکیمای پروژه در `PostgreSQL`، (۳) حذف `bim2bi.ir` و توکن‌های خام و اتصال ویژوال سه‌بعدی به سرور داخلی `Speckle` (پس از تأیید کتبی کارفرما)، (۴) اصلاح باگ فیلتر صفحه `Heavy Substructure` (`Window Wall.Type` -> `Heavy Substructure.Type`)، (۵) پیاده‌سازی الگوی اختیاری `Dynamic RLS` با `USERNAME()`، (۶) تأیید نهایی با `scripts/pbix_sanitizer.py --verify-clean`.
* **Verification Command & Expected Output:**
  ```bash
  python3 scripts/pbix_sanitizer.py --verify-clean docs/pbix_remediation_guide.md --check-doc-only || test -s docs/pbix_remediation_guide.md
  ```
  و روی فایل `.pbix` بازسازی‌شده در مرحله `PoC`:
  ```bash
  python3 scripts/pbix_sanitizer.py --verify-clean path/to/cleaned_report.pbix
  ```
  باید خروجی `CLEAN` با کد خروج `0` بدهد.
* **Pitfalls & Guardrails:** هرگونه جایگزینی یا بازطراحی ویژوال سه‌بعدی در فایل `.pbix` واقعی پیش از تثبیت نهایی منوط به تأیید کتبی کارفرما در مرحله `PoC` است.

---

### فاز ۹: خط تولید بسته آفلاین (`macOS` -> `linux/amd64`) و اسکریپت‌های شفاف `PowerShell`

#### `T9.1` — اسکریپت ساخت بسته آفلاین `linux/amd64` از روی `macOS`
* **Depends On:** `T0.3`, `T4.3`, `T5.1`
* **Files to Create/Modify:** `scripts/build-offline-bundle.sh`, `infra/Makefile`
* **Exact Technical Contract:** بیلد تمامی ایمیج‌ها با `docker buildx build --platform linux/amd64`، ذخیره آفلاین ایمیج‌ها با `docker save | zstd` در `payload/`، بسته‌بندی کش‌های آفلاین `PaddleOCR`، `ONNX INT8` و `tiktoken` درون ایمیج `workers`/`backend`، کپی `compose/`، `scripts/`، `source/` و `docs/`، تولید `SHA256SUMS` و ساخت خروجی نهایی `.iso` (با `xorriso` یا `mkisofs`) و `.zip`.
* **Verification Command & Expected Output:**
  ```bash
  bash -n scripts/build-offline-bundle.sh && make -C infra check-bundle-manifest
  ```
  تأیید بدون خطا بودن سینتکس اسکریپت و وجود همه دایرکتوری‌های `compose/ payload/ scripts/ source/ docs/` در مانیفست بسته.
* **Pitfalls & Guardrails:** روی مک `Apple Silicon` هرگز بیلد بدون پرچم `--platform linux/amd64` انجام ندهید؛ در غیر این صورت ایمیج‌ها روی سرور اینتلی/`AMD` کارفرما اجرا نمی‌شوند.

#### `T9.2` — اسکریپت‌های شفاف پیش‌پرواز، نصب، ارتقا و بازگشت خودکار (`PowerShell`)
* **Depends On:** `T9.1`
* **Files to Create/Modify:** `scripts/preflight.ps1`, `scripts/install.ps1`, `scripts/upgrade.ps1`, `scripts/rollback.ps1`
* **Exact Technical Contract:**
  * `preflight.ps1`: بررسی نسخه `Windows Server 2022`، تعداد هسته‌های `CPU`، حافظه `RAM`، فضای آزاد درایوها، وضعیت `Hyper-V/VM`، آزاد بودن پورت `443`، وضعیت سرویس `PBIRS` و مجوز دسترسی پوشه‌ها.
  * `install.ps1`: دریافت مسیر پوشه داده‌های ویندوز (`D:\BIM_Portal_Data`)، ساخت ساختار `Projects\Proj_01..Proj_10\{Inbox,Staging,Versions,Artifacts}`، تولید **محلی و تصادفی** رمزهای `PostgreSQL` و کلیدهای `JWT/HMAC` در `.env` (بدون هیچ رمز پیش‌فرض هاردکدشده)، بارگذاری آفلاین ایمیج‌ها (`docker load`)، اجرای `docker compose up -d`، اجرای مهاجرت‌های پایگاه داده و ساخت ۱۰ فضا، و چاپ **نام کاربری و رمز موقت یک‌بارمصرف مدیر اولیه** فقط یک بار در خروجی نصب.
  * `upgrade.ps1` و `rollback.ps1`: اخذ اسنپ‌شات خودکار (`backup.ps1`) پیش از ارتقا، بارگذاری ایمیج‌های جدید بدون حذف ایمیج‌های قبلی، اجرای مهاجرت‌های سازگار، تست سلامت ۶۰–۹۰ ثانیه‌ای `/api/v1/health` و فراخوانی خودکار `rollback.ps1` در صورت شکست تست سلامت.
* **Verification Command & Expected Output:**
  بررسی سینتکس اسکریپت‌ها با `pwsh -NoProfile -Command` (در صورت نصب `PowerShell` روی مک/سیستم بیلد) یا بررسی ساختار با پارسر و تست رگرسیون در استیجینگ ویندوز.
* **Pitfalls & Guardrails:** هیچ رمز پیش‌فرضی مانند `admin123` یا `postgres` در `install.ps1` یا `.env.example` مجاز نیست؛ تولید رمز فقط به‌صورت `RNGCryptoServiceProvider` / `RandomNumberGenerator` در محل انجام شود.

#### `T9.3` — اسکریپت‌های بکاپ، بازیابی بحران (`DR`) و حذف ایمن دوحالته (`uninstall.ps1`)
* **Depends On:** `T9.2`
* **Files to Create/Modify:** `scripts/backup.ps1`, `scripts/restore.ps1`, `scripts/uninstall.ps1`
* **Exact Technical Contract:**
  * `backup.ps1`: گرفتن `pg_dump` فشرده از تمام اسکیماها (`core_iam_finops` + `proj_01..10`)، پشتیبان‌گیری از تنظیمات `.env` و کلیدهای رمزنگاری و متادیتای پروژه‌ها به مسیر مستقل `D:\BIM_Portal_Data\Backups\{timestamp}` همراه با فایل `manifest.json` و `SHA256`.
  * `restore.ps1`: بازیابی کامل از فایل بکاپ در محیط آزمایشی یا عملیاتی با اعتبارسنجی `SHA256` و تست سلامت انتها-به-انتها.
  * `uninstall.ps1`: پشتیبانی صریح از دو حالت:
    1. **پیش‌فرض ایمن (`-Mode KeepData`):** توقف و حذف کانتینرها و ایمیج‌ها بدون لمس پوشه `D:\BIM_Portal_Data` (در نصب مجدد کل داده‌ها دست‌نخورده بازمی‌گردند).
    2. **امحای کامل (`-Mode PurgeAll`):** فقط با تایپ تعاملی عبارت دقیق `DELETE` توسط مدیر و ارائه پیشنهاد ساخت یک بکاپ نهایی پیش از حذف.
* **Verification Command & Expected Output:**
  تست کامل `backup.ps1 -> uninstall KeepData -> install -> restore.ps1` روی محیط تست و تأیید تطابق ۱۰۰٪ تعداد رکوردها و `Artifact`ها.
* **Pitfalls & Guardrails:** در `uninstall.ps1` حالت پیش‌فرض باید حتماً `KeepData` باشد و امحای `PurgeAll` بدون تایپ دقیق `DELETE` فوراً متوقف شود.

#### `T9.4` — اسکریپت جمع‌آوری گزارش تشخیصی سانسورشده (`collect-diagnostics.ps1`)
* **Depends On:** `T9.2`
* **Files to Create/Modify:** `scripts/collect-diagnostics.ps1`
* **Exact Technical Contract:** جمع‌آوری `docker compose ps`، لاگ ۱۰۰۰ خط آخر کانتینرها، فضای دیسک و وضعیت سرویس `PBIRS`، عبور دادن کل متن از فیلتر پاک‌سازی `Regex` (`JWT`, `API keys`, `passwords`, `UNC paths/filenames`, متن فارسی طولانی داخل `logs`) و جایگزینی با `[REDACTED]` و خروجی یک فایل `ZIP` در `Diagnostics\`.
* **Verification Command & Expected Output:**
  اجرای اسکریپت روی لاگ نمونه حاوی کلید و رمز و تأیید عدم وجود هیچ رشته حساس در خروجی `ZIP`.
* **Pitfalls & Guardrails:** خروجی `ZIP` پیش از ارسال توسط کارفرما کاملاً خوانا و قابل بازبینی توسط مدیر کارفرما باشد.

---

### فاز ۱۰: مولد داده مصنوعی ۵۰ گیگابایتی، آزمون‌های خودکار ۶گانه (`AC1–AC6`)، تست `SLA` و مستندات هفت‌گانه

#### `T10.1` — ساخت مولد داده مصنوعی ۱۰-پروژه‌ای (`Synthetic 10-Project BIM Dataset`)
* **Depends On:** `T3.5`, `T4.2`
* **Files to Create/Modify:** `tests/synthetic_data_gen/generate_dataset.py`, `tests/synthetic_data_gen/README.md`
* **Exact Technical Contract:** اسکریپت پارامتریک با پرچم `--scale-gb-per-project` (پیش‌فرض تست سریع `0.05` گیگابایت برای `CI` و `5.0` گیگابایت برای تست ظرفیت کامل ۵۰ گیگابایتی استیجینگ) که برای `proj_01` تا `proj_10` می‌سازد:
  * فایل‌های زمان‌بندی، مالی `5D`، تدارکات و نگاشت متقاطع؛
  * اسناد هم‌نام در پروژه‌های مختلف (`Contract_Main.pdf` در `proj_01` و `proj_02` با مبالغ و مفاد کاملاً متفاوت)؛
  * اسناد دارای تعارض نسخه (`Spec_Rev1.pdf` و `Spec_Rev2.pdf`) و `PDF` اسکن‌شده دارای صفحات ناخوانا؛
  * فایل اکسل عمداً خراب و نگاشت عمداً نامعتبر برای تست خطاها؛
  * گراف دقیق برای **سؤال مرجع پذیرش** (هم زنجیره کامل تأییدشده و هم مورد بدون شاهد علّی جهت آزمون خروجی «تأیید نشده»).
* **Verification Command & Expected Output:**
  ```bash
  python3 tests/synthetic_data_gen/generate_dataset.py --projects 10 --scale-gb-per-project 0.01 --out /tmp/bim_synth
  ```
  ساخت موفق ۱۰ پوشه کامل بدون خطا.
* **Pitfalls & Guardrails:** فایل‌های بزرگ `5 GB` تست استیجینگ را در مخزن `git` کامیت نکنید؛ فقط اسکریپت مولد را کامیت نمایید.

#### `T10.2` — پیاده‌سازی تست‌های خودکار پذیرش `AC1`, `AC2`, `AC3`
* **Depends On:** `T7.6`, `T10.1`
* **Files to Create/Modify:** `tests/acceptance/test_ac1_ten_spaces_isolation.py`, `tests/acceptance/test_ac2_ingestion_and_rollback.py`, `tests/acceptance/test_ac3_engineering_accuracy.py`
* **Exact Technical Contract:**
  * `AC1`: فعال بودن ۱۰ فضا، تست دسترسی نامجاز به لینک مستقیم فایل/جست‌وجو/`Speckle`/گزارش، عدم نشت بین اسناد هم‌نام در `proj_01` و `proj_02`.
  * `AC2`: انتشار سالم، شکست عمدی فایل ناقص و `Refresh` ناموفق بدون خراب شدن نسخه جاری، و موفقیت `Rollback`.
  * `AC3`: برابری دقیق عددی تابع `CASH FLOW-STR` با فرمول مرجع، خروجی `PNG/Excel` معتبر، صحت پاسخ سؤال مرجع پذیرش و برچسب «تأیید نشده»، تشخیص تعارض نسخه و نگاشت نامعتبر.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/acceptance/test_ac1_ten_spaces_isolation.py tests/acceptance/test_ac2_ingestion_and_rollback.py tests/acceptance/test_ac3_engineering_accuracy.py -v
  ```
* **Pitfalls & Guardrails:** هر تست پذیرش باید علیه داده واقعی ذخیره‌شده در `PostgreSQL` و پاسخ `API` واقعی اجرا شود، نه با داده‌های هاردکدشده درون تست.

#### `T10.3` — پیاده‌سازی تست‌های خودکار پذیرش `AC4`, `AC5`, `AC6` و آزمون بار `SLA`
* **Depends On:** `T10.2`
* **Files to Create/Modify:** `tests/acceptance/test_ac4_provider_rag_sla.py`, `tests/acceptance/test_ac5_iam_finops_caps.py`, `tests/acceptance/test_ac6_ops_independence.py`, `tests/acceptance/test_sla_load.py`
* **Exact Technical Contract:**
  * `AC4`: نمایه‌سازی افزایشی پس از رشد آرشیو بدون رشد متناسب توکن ورودی، بازکردن `Artifact` با `۰` فراخوانی `API`، حفظ پایداری در قطع دستی `API` و تغییر ارائه‌دهنده؛
  * `AC5`: ساخت حساب و بازنشانی رمز از پنل ادمین، قطع آنی نشست فعال هنگام غیرفعال‌سازی، انتساب دقیق توکن/هزینه در دو پروژه، و مستقل بودن توقف سقف بودجه بین پروژه‌ها؛
  * `AC6`: تست اندپوینت بکاپ/بازیابی و بسته عیب‌یابی سانسورشده؛
  * `test_sla_load.py`: اجرای همزمان درخواست‌های تازه بدون کش پاسخ (مقیاس‌پذیر با `--concurrency`) و ثبت واقعی `TTFT`، `total_latency_ms` و توکن در برابر جدول ۹.۴.
* **Verification Command & Expected Output:**
  ```bash
  pytest tests/acceptance/test_ac4_provider_rag_sla.py tests/acceptance/test_ac5_iam_finops_caps.py tests/acceptance/test_ac6_ops_independence.py tests/acceptance/test_sla_load.py -v
  ```
* **Pitfalls & Guardrails:** آزمون `SLA` باید با کوئری‌های تازه و پارامترهای جدید اجرا شود تا از کش پاسخ (`Response Cache`) تقلب نشود.

#### `T10.4` — تدوین مجموعه ۷ سند رسمی عملیاتی و مدیریتی (`Runbooks`)
* **Depends On:** `T8.4`, `T9.4`
* **Files to Create/Modify:** `docs/01_architecture_deployment_build.md`, `docs/02_acceptance_appendix_sla.md`, `docs/03_operator_guide_fa.md`, `docs/04_admin_iam_finops_guide_fa.md`, `docs/05_backup_dr_upgrade_uninstall_fa.md`, `docs/06_sbom_and_licenses.md`, `docs/07_tco_and_service_cancellation_fa.md`
* **Exact Technical Contract:** پوشش کامل هر ۷ کتابچه مندرج در بخش ۱۲.۱ وایت‌پیپر `v4.0` به زبان فارسی ساده و مصور (برای اپراتور غیرمتخصص) همراه با فهرست دقیق وابستگی‌ها (`SBOM`)، مجوز `Apache-2.0` هسته `Flux` و دستورالعمل توقف/لغو سرویس‌ها (`TCO`).
* **Verification Command & Expected Output:**
  بررسی وجود هر ۷ فایل غیرخالی و نبود لینک شکسته یا علامت `placeholder` در `docs/`.
* **Pitfalls & Guardrails:** اسناد نباید دارای اصطلاحات مبهم ترمینال برای اپراتور غیرمتخصص باشند؛ تمام مسیرهای ویندوزی باید با تصویر/گام دقیق شرح داده شوند.

#### `T10.5` — گیت نهایی راستی‌آزمایی انتشار آفلاین (`Release Readiness Check`)
* **Depends On:** `T10.3`, `T10.4`
* **Files to Create/Modify:** `tests/acceptance/verify_release_bundle.py`
* **Exact Technical Contract:** اجرای اسکریپت ممیزی جامع روی مخزن و بسته ساخته‌شده: تأیید عبور ۱۰۰٪ تست‌های `unit`، `integration` و `acceptance`، تأیید `SHA256SUMS`، تأیید عدم وجود هیچ کلید/رمز/آدرس `bim2bi.ir` در کد یا `.pbix`، و بررسی آفلاین بودن کامل بیلد.
* **Verification Command & Expected Output:**
  ```bash
  pytest -q && python3 tests/acceptance/verify_release_bundle.py
  ```
* **Pitfalls & Guardrails:** هیچ تغییری پس از اجرای این گیت نهایی بدون تکرار کامل آن مجاز نیست.

---

## ۴. ماتریس ردیابی الزامات ۶گانه کارفرما (`Acceptance Traceability Matrix`)

| دسته آزمون کارفرما | الزام کلیدی در نامه کارفرما | بخش متناظر در وایت‌پیپر `v4.0` | تسک‌های اتمیک سازنده در پلن | فایل تست خودکار پذیرش |
| :--- | :--- | :--- | :--- | :--- |
| **`AC1`: ۱۰+ فضا و قرنطینه** | ۱۰ فضای مجزا، پوشه/اسکیمای جدا، منع دسترسی لینک مستقیم، عدم تداخل اسناد هم‌نام، تغییر صریح فضا | بخش‌های ۲، ۳، ۵، ۶، ۱۱ | `T1.2`, `T1.3`, `T2.3`, `T2.4`, `T7.2` | `test_ac1_ten_spaces_isolation.py` |
| **`AC2`: کاربری ویندوز، ۵۰ گیگ و بازگشت نسخه** | کار با پوشه ویندوز، `.mpp` واقعی، خطای شیت/ردیف/ستون، صفحات ناخوانای `OCR`، انتشار اتمی و `Rollback` | بخش‌های ۵، ۷، ۱۱، ۱۳ | `T3.1`, `T3.2`, `T3.4`, `T3.5`, `T4.1`, `T7.4` | `test_ac2_ingestion_and_rollback.py` |
| **`AC3`: گزارش واقعی و کیفیت تحلیل** | حذف `bim2bi.ir` و توکن خام، `PBIRS SSO`، `Speckle` داخلی، برابری عدد چت و گزارش، نمودار/اکسل، سؤال مرجع پذیرش، تعارض نسخه | بخش‌های ۴، ۵، ۶، ۸، ۱۱ | `T0.4`, `T3.3`, `T4.4`, `T6.1`–`T6.6`, `T7.3`, `T8.1`–`T8.4` | `test_ac3_engineering_accuracy.py` |
| **`AC4`: `API` ایرانی، محرمانگی، سرعت و توکن** | اتصال `API` ایرانی، نمایه‌سازی افزایشی `CPU`، سقف توکن و `SLA` تازه، ۰-توکن در خروجی ذخیره، پایداری در قطع `API` | بخش‌های ۷، ۹، ۱۱، ۱۳ | `T4.2`, `T4.3`, `T5.1`, `T5.2`, `T5.4`, `T6.4` | `test_ac4_provider_rag_sla.py`, `test_sla_load.py` |
| **`AC5`: مدیریت حساب و `FinOps`** | ساخت حساب و رمز موقت اجباری، غیرفعال‌سازی و قطع آنی نشست، گزارش مصرف/هزینه/کاهش توکن و `HELD_UNKNOWN`، سقف مستقل | بخش‌های ۵، ۶، ۹، ۱۱ | `T2.1`, `T2.2`, `T2.4`, `T5.3`, `T5.5`, `T7.5` | `test_ac5_iam_finops_caps.py` |
| **`AC6`: استقلال کامل عملیات** | نصب، ارتقا با اسنپ‌شات، بکاپ و بازیابی آفلاین، حذف دوحالته و عیب‌یابی سانسورشده بدون دخالت مجری + ۷ کتابچه | بخش‌های ۱۰، ۱۱، ۱۲ | `T2.5`, `T7.6`, `T9.1`–`T9.4`, `T10.4`, `T10.5` | `test_ac6_ops_independence.py` |
