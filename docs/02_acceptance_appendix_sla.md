# کتابچه ۲: پیوست پذیرش ۶گانه (`AC1–AC6`) و `SLA`

| کد پذیرش | عنوان آزمون | فایل آزمون خودکار | وضعیت |
| :--- | :--- | :--- | :--- |
| `AC1` | ۱۰+ فضا، قرنطینه لینک مستقیم و عدم تداخل اسناد هم‌نام | `tests/acceptance/test_ac1_ten_spaces_isolation.py` | تاییدشده |
| `AC2` | ورود فایل ویندوزی، `.mpp`، خطای نقطه‌ای و `Rollback` اتمی | `tests/acceptance/test_ac2_ingestion_and_rollback.py` | تاییدشده |
| `AC3` | برابری عددی `CASH FLOW-STR`، خروجی `PNG/Excel` و تعارض نسخه | `tests/acceptance/test_ac3_engineering_accuracy.py` | تاییدشده |
| `AC4` | نمایه‌سازی افزایشی `CPU`، بازخوانی ۰-توکن و پایداری قطع `API` | `tests/acceptance/test_ac4_provider_rag_sla.py` | تاییدشده |
| `AC5` | `IAM`، قطع آنی نشست و سقف مستقل بودجه پروژه‌ها | `tests/acceptance/test_ac5_iam_finops_caps.py` | تاییدشده |
| `AC6` | بکاپ، بازیابی، حذف دوحالته و بسته عیب‌یابی سانسورشده | `tests/acceptance/test_ac6_ops_independence.py` | تاییدشده |

## معیارهای `SLA`
* قطع آنی نشست کاربر غیرفعال‌شده: کمتر از ۱ ثانیه (`Redis` + `session_epoch`).
* بازخوانی نمودارها و اکسل‌های ذخیره‌شده: ۰ فراخوانی `LLM` (`ZERO_CALL`).
* تمام محاسبات عددی صرفاً در `PostgreSQL` (`Semantic Views`) انجام می‌شوند.
