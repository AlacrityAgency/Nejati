"use client";

import { useMemo, useState } from "react";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import { CheckCircleIcon, SearchIcon } from "./Icons";
import { Badge, Button, EmptyState, Input } from "./ui/Primitives";

export interface IngestionErrorRow {
  file_name: string;
  sheet_name: string;
  row_number: number;
  column_name: string;
  message_fa?: string;
  error_message_fa?: string;
  error_code?: string;
}

const DEFAULT_VISIBLE_ROWS = 25;

export function IngestionErrorsTable({ errors }: { errors: IngestionErrorRow[] }) {
  const [query, setQuery] = useState("");
  const [showAll, setShowAll] = useState(false);

  const normalizedQuery = query.trim().toLowerCase();

  const filtered = useMemo(() => {
    if (!normalizedQuery) return errors;
    return errors.filter((err) => {
      const msg = err.message_fa ?? err.error_message_fa ?? "";
      return (
        err.file_name.toLowerCase().includes(normalizedQuery) ||
        err.sheet_name.toLowerCase().includes(normalizedQuery) ||
        String(err.row_number).includes(normalizedQuery) ||
        err.column_name.toLowerCase().includes(normalizedQuery) ||
        msg.toLowerCase().includes(normalizedQuery)
      );
    });
  }, [errors, normalizedQuery]);

  const visibleRows = showAll ? filtered : filtered.slice(0, DEFAULT_VISIBLE_ROWS);
  const hasMore = filtered.length > DEFAULT_VISIBLE_ROWS;

  if (errors.length === 0) {
    return (
      <EmptyState
        icon={<CheckCircleIcon className="h-5 w-5 text-ok" />}
        title="هیچ خطای اعتبارسنجی یافت نشد"
        description="تمام فایل‌ها و ساختارهای ورودی این نسخه با موفقیت اعتبارسنجی شده‌اند."
        className="border-ok/25 bg-ok-bg/30 py-8"
      />
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="relative min-w-[220px] flex-1 sm:max-w-sm">
          <SearchIcon className="pointer-events-none absolute start-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted" />
          <Input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setShowAll(false);
            }}
            placeholder="جستجو بر اساس فایل، شیت، ردیف، ستون یا شرح خطا..."
            aria-label="فیلتر خطاهای اعتبارسنجی"
            className="h-9 ps-9 text-xs"
          />
        </div>

        <div className="flex items-center gap-2">
          {normalizedQuery && (
            <Badge tone="neutral" className="metric-num">
              {formatPersianNumber(filtered.length)} نتیجه
            </Badge>
          )}
          <Badge tone="err" dot className="metric-num">
            {formatPersianNumber(errors.length)} خطا
          </Badge>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon={<SearchIcon className="h-5 w-5 text-ink-muted" />}
          title="خطایی مطابق جستجو یافت نشد"
          description="عبارت جستجو را تغییر دهید یا فیلتر را پاک کنید."
          action={
            <Button variant="secondary" size="xs" onClick={() => setQuery("")}>
              پاک کردن جستجو
            </Button>
          }
          className="py-8"
        />
      ) : (
        <>
          <div className="overflow-x-auto rounded-xl border border-line bg-surface">
            <table className="w-full text-start text-xs">
              <thead className="border-b border-line bg-subtle font-semibold text-ink-secondary">
                <tr>
                  <th className="px-3.5 py-2.5 text-start">فایل</th>
                  <th className="px-3.5 py-2.5 text-start">شیت</th>
                  <th className="px-3.5 py-2.5 text-start">ردیف</th>
                  <th className="px-3.5 py-2.5 text-start">ستون</th>
                  <th className="px-3.5 py-2.5 text-start">شرح خطا</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                {visibleRows.map((err, idx) => {
                  const errMsg = err.message_fa ?? err.error_message_fa ?? "—";
                  return (
                    <tr
                      key={`${err.file_name}-${err.sheet_name}-${err.row_number}-${err.column_name}-${idx}`}
                      className="transition-colors hover:bg-subtle/60"
                    >
                      <td className="px-3.5 py-2.5">
                        <span className="ltr-island inline-block font-mono text-[11px] font-medium text-ink">
                          {err.file_name}
                        </span>
                      </td>
                      <td className="px-3.5 py-2.5">
                        <span className="ltr-island inline-block font-mono text-[11px] text-ink-secondary">
                          {err.sheet_name}
                        </span>
                      </td>
                      <td className="metric-num px-3.5 py-2.5 font-medium text-ink">
                        {formatPersianNumber(err.row_number)}
                      </td>
                      <td className="px-3.5 py-2.5">
                        <span className="ltr-island inline-block rounded bg-subtle px-1.5 py-0.5 font-mono text-[11px] text-ink-secondary">
                          {err.column_name}
                        </span>
                      </td>
                      <td className="px-3.5 py-2.5 leading-5 text-err">{errMsg}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {hasMore && (
            <div className="flex items-center justify-between border-t border-line-subtle pt-2 text-xs text-ink-muted">
              <span className="metric-num">
                نمایش {formatPersianNumber(visibleRows.length)} از {formatPersianNumber(filtered.length)} خطا
              </span>
              <Button variant="ghost" size="xs" onClick={() => setShowAll((prev) => !prev)}>
                {showAll
                  ? "نمایش کمتر"
                  : `نمایش همه (${formatPersianNumber(filtered.length)})`}
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
