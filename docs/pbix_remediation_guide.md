# راهنمای فنی و چک‌لیست تبدیل فایل `.pbix` کارفرما به نسخه سازگار `PBIRS` (`T8.4`)

این راهنما برای تبدیل فایل مرجع `-3338294583669416189_153348618016370.pbix` به نسخه کاملاً آفلاین و سازگار با `Power BI Report Server` تدوین شده است.

## ۱. چک‌لیست گام‌به‌گام بازسازی در `Power BI Desktop (Optimized for Report Server)`

1. **تبدیل فرمت `PBIR v2.0` به فرمت کلاسیک `Report Server`:**
   - فایل `.pbix` فعلی با ساختار `PBIR v2.0` ذخیره شده است که در `PBIRS` پشتیبانی نمی‌شود.
   - در `Power BI Desktop (Optimized for Report Server)`، صفحات (`STR`, `CASH FLOW-STR`, `Window Wall`, `Heavy Substructure`) را با فرمت کلاسیک بازسازی و ذخیره کنید.
2. **جایگزینی ویژوال `cardVisual`:**
   - ویژوال‌های جدید `cardVisual` را با کارت استاندارد (`Card`) سازگار با `PBIRS` جایگزین کنید.
3. **اتصال منبع داده به `PostgreSQL` (`Semantic Views`):**
   - به‌جای داده‌های `Import` ایستا، گزارش را به ویوهای اسکیمای پروژه (`v_4d_delayed_activities`, `v_5d_cost_summary`, `fn_cashflow_str_summary`) با رول ایزوله `pbirs_reader_proj_XX` متصل کنید.
4. **حذف کامل `bim2bi.ir`، ایمیل و توکن‌های خام و اتصال به `Speckle` داخلی:**
   - هرگونه آدرس `https://bim2bi.ir` و توکن متنی را حذف کرده و (پس از تأیید کتبی کارفرما در مرحله `PoC`) ویژوال سه‌بعدی را به آدرس داخلی `https://{PORTAL_DOMAIN}/speckle` متصل کنید.
5. **اصلاح باگ فیلتر صفحه `Heavy Substructure`:**
   - در گزارش فعلی، دو ویژوال در صفحه `Heavy Substructure` به اشتباه به فیلتر `Window Wall.Type` ارجاع داده‌اند؛ آن را به `Heavy Substructure.Type` اصلاح کنید.
6. **الگوی اختیاری `Dynamic RLS` با `USERNAME()`:**
   - هویت کاربر از طریق `Edge Auth` و افزونه `BimPortalCustomAuth` به تابع `USERNAME()` در `DAX` تحویل داده می‌شود.
7. **تأیید نهایی پیش از استقرار:**
   ```bash
   python3 scripts/pbix_sanitizer.py --verify-clean path/to/cleaned_report.pbix
   ```
   خروجی باید `CLEAN` با کد خروج `0` باشد.
