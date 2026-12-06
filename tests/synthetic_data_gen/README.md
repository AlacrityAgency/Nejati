# مولد داده مصنوعی ۱۰-پروژه‌ای (`T10.1`)

این اسکریپت برای تولید دیتاست آزمایشی ۱۰ پروژه (`proj_01` تا `proj_10`) در تست‌های خودکار `CI` و آزمون ظرفیت ۵۰ گیگابایتی استیجینگ استفاده می‌شود.

```bash
# تست سریع CI:
python3 tests/synthetic_data_gen/generate_dataset.py --projects 10 --scale-gb-per-project 0.01 --out /tmp/bim_synth

# تست ظرفیت ۵۰ گیگابایتی استیجینگ:
python3 tests/synthetic_data_gen/generate_dataset.py --projects 10 --scale-gb-per-project 5.0 --out /tmp/bim_synth_50g
```
