export function formatPersianNumber(value: number | string | null | undefined): string {
  if (value === null || value === undefined) return "—";
  const num = typeof value === "string" ? Number(value) : value;
  if (Number.isNaN(num)) return String(value);
  return new Intl.NumberFormat("fa-IR").format(num);
}

export function formatMicrosToToman(micros: number): string {
  // 10 micros = 1 Rial -> 100 micros = 1 Toman (or display exact micros unit)
  return formatPersianNumber(micros);
}
