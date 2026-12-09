"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { AlertTriangleIcon, LockIcon, UserIcon } from "./Icons";

interface UserItem {
  user_id: string;
  username: string;
  is_system_admin: boolean;
  is_active: boolean;
  must_change_password: boolean;
  session_epoch: number;
}

const ALL_DOMAINS = [
  { key: "4D_PLANNING", label: "زمان‌بندی ۴D" },
  { key: "5D_COST", label: "هزینه ۵D" },
  { key: "PROCUREMENT", label: "تدارکات" },
  { key: "CONTRACTS_DOCS", label: "قرارداد و اسناد" },
];

export function AdminIamTab() {
  const [users, setUsers] = useState<UserItem[]>([]);
  const [newUsername, setNewUsername] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [oneTimeModalPw, setOneTimeModalPw] = useState<string | null>(null);
  const [memberUserId, setMemberUserId] = useState("");
  const [memberProjectId, setMemberProjectId] = useState("00000000-0000-0000-0000-000000000101");
  const [memberRole, setMemberRole] = useState<"MANAGER" | "OPERATOR" | "VIEWER">("OPERATOR");
  const [memberDomains, setMemberDomains] = useState<string[]>(ALL_DOMAINS.map((d) => d.key));
  const [memberMsg, setMemberMsg] = useState<string | null>(null);

  async function loadUsers() {
    try {
      const list = await apiFetch<UserItem[]>("/api/v1/admin/users");
      setUsers(list);
    } catch {
      setUsers([]);
    }
  }

  useEffect(() => {
    loadUsers();
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiFetch<{ one_time_temp_password: string }>("/api/v1/admin/users", {
      method: "POST",
      body: JSON.stringify({ username: newUsername, is_system_admin: isAdmin }),
    });
    setOneTimeModalPw(res.one_time_temp_password);
    setNewUsername("");
    await loadUsers();
  }

  async function handleResetPassword(userId: string) {
    const res = await apiFetch<{ one_time_temp_password: string }>(
      `/api/v1/admin/users/${userId}/reset-password`,
      { method: "POST" }
    );
    setOneTimeModalPw(res.one_time_temp_password);
    await loadUsers();
  }

  async function handleDisable(userId: string) {
    await apiFetch(`/api/v1/admin/users/${userId}/disable`, { method: "POST" });
    await loadUsers();
  }

  function toggleDomain(domainKey: string) {
    setMemberDomains((prev) =>
      prev.includes(domainKey) ? prev.filter((d) => d !== domainKey) : [...prev, domainKey]
    );
  }

  async function handleUpdateMembership(e: React.FormEvent) {
    e.preventDefault();
    if (!memberUserId) return;
    setMemberMsg(null);
    try {
      await apiFetch(`/api/v1/admin/users/${memberUserId}/memberships`, {
        method: "PUT",
        body: JSON.stringify({
          memberships: [
            {
              project_id: memberProjectId,
              role_code: memberRole,
              allowed_domains: memberDomains,
            },
          ],
        }),
      });
      setMemberMsg("عضویت و دسترسی حوزه‌های RLS با موفقیت به‌روزرسانی شد.");
    } catch {
      setMemberMsg("خطا در به‌روزرسانی عضویت پروژه.");
    }
  }

  return (
    <div className="space-y-5">
      <form
        onSubmit={handleCreate}
        className="flex flex-wrap items-end gap-4 rounded-2xl border border-line bg-surface p-5 shadow-sm"
      >
        <div className="min-w-[220px] flex-1">
          <label htmlFor="iam-username" className="mb-1.5 block text-xs font-medium text-ink-secondary">
            نام کاربری جدید
          </label>
          <input
            id="iam-username"
            type="text"
            required
            dir="ltr"
            value={newUsername}
            onChange={(e) => setNewUsername(e.target.value)}
            className="w-full rounded-xl border border-line-strong bg-subtle px-3 py-2 text-left text-sm text-ink outline-none focus:border-brand"
          />
        </div>

        <label className="flex items-center gap-2 pb-2 text-xs font-medium text-ink">
          <input
            type="checkbox"
            checked={isAdmin}
            onChange={(e) => setIsAdmin(e.target.checked)}
            className="h-4 w-4 rounded accent-brand"
          />
          <span>مدیر سامانه</span>
        </label>

        <button
          type="submit"
          className="inline-flex items-center gap-1.5 rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
        >
          <UserIcon className="h-3.5 w-3.5" />
          <span>ساخت کاربر</span>
        </button>
      </form>

      {oneTimeModalPw && (
        <div className="rounded-2xl border border-warn/40 bg-warn-bg p-4">
          <div className="flex items-center gap-2 text-sm font-bold text-warn">
            <AlertTriangleIcon className="h-4 w-4" />
            <span>رمز موقت یک‌بارمصرف</span>
          </div>
          <p className="mt-1 text-xs text-ink-secondary">
            این رمز فقط یک بار نمایش داده می‌شود و پس از بستن قابل بازیابی نیست.
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <code
              className="rounded-lg border border-line bg-surface px-3 py-1.5 font-mono text-sm font-bold text-brand"
              dir="ltr"
            >
              {oneTimeModalPw}
            </code>
            <button
              type="button"
              onClick={() => void navigator.clipboard?.writeText(oneTimeModalPw)}
              className="rounded-lg border border-brand/30 bg-brand-subtle px-3 py-1.5 text-xs font-semibold text-brand hover:bg-brand hover:text-brand-on"
            >
              کپی رمز
            </button>
            <button
              type="button"
              onClick={() => setOneTimeModalPw(null)}
              className="rounded-lg border border-line-strong bg-surface px-3 py-1.5 text-xs font-medium text-ink hover:bg-elevated"
            >
              بستن
            </button>
          </div>
        </div>
      )}

      <div className="overflow-x-auto rounded-2xl border border-line bg-surface shadow-sm">
        <table className="w-full text-start text-xs">
          <thead className="border-b border-line bg-subtle font-bold text-ink-secondary">
            <tr>
              <th className="px-4 py-3 text-start">نام کاربری</th>
              <th className="px-4 py-3 text-start">وضعیت</th>
              <th className="px-4 py-3 text-start">تغییر رمز</th>
              <th className="px-4 py-3 text-start">عملیات</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {users.map((u) => (
              <tr key={u.user_id} className="transition-colors hover:bg-subtle">
                <td className="px-4 py-3 font-mono text-brand" dir="ltr">
                  {u.username}
                </td>
                <td className="px-4 py-3">
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                      u.is_active ? "bg-ok-bg text-ok" : "bg-err-bg text-err"
                    }`}
                  >
                    {u.is_active ? "فعال" : "غیرفعال"}
                  </span>
                </td>
                <td className="px-4 py-3 text-ink-secondary">
                  {u.must_change_password ? "الزامی" : "عادی"}
                </td>
                <td className="flex flex-wrap gap-2 px-4 py-3">
                  <button
                    type="button"
                    onClick={() => handleResetPassword(u.user_id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-line-strong bg-subtle px-2.5 py-1 text-xs font-medium text-ink hover:bg-elevated"
                  >
                    <LockIcon className="h-3 w-3" />
                    <span>بازنشانی رمز</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDisable(u.user_id)}
                    className="rounded-lg border border-err/30 bg-err-bg px-2.5 py-1 text-xs font-semibold text-err hover:opacity-90"
                  >
                    قطع نشست و غیرفعال‌سازی
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* فرم تخصیص نقش و حوزه‌های RLS پروژه */}
      <form
        onSubmit={handleUpdateMembership}
        className="space-y-4 rounded-2xl border border-line bg-surface p-5 shadow-sm"
      >
        <h3 className="text-sm font-bold text-ink">تخصیص نقش و حوزه‌های RLS پروژه</h3>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="member-user" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              کاربر
            </label>
            <select
              id="member-user"
              required
              value={memberUserId}
              onChange={(e) => setMemberUserId(e.target.value)}
              className="w-full rounded-xl border border-line-strong bg-subtle px-3 py-2 text-xs text-ink outline-none focus:border-brand"
            >
              <option value="">انتخاب کاربر...</option>
              {users.map((u) => (
                <option key={u.user_id} value={u.user_id}>
                  {u.username}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="member-project" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              شناسه پروژه
            </label>
            <input
              id="member-project"
              type="text"
              dir="ltr"
              required
              value={memberProjectId}
              onChange={(e) => setMemberProjectId(e.target.value)}
              className="w-full rounded-xl border border-line-strong bg-subtle px-3 py-2 text-left text-xs text-ink outline-none focus:border-brand"
            />
          </div>
          <div>
            <label htmlFor="member-role" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              نقش
            </label>
            <select
              id="member-role"
              value={memberRole}
              onChange={(e) => setMemberRole(e.target.value as "MANAGER" | "OPERATOR" | "VIEWER")}
              className="w-full rounded-xl border border-line-strong bg-subtle px-3 py-2 text-xs text-ink outline-none focus:border-brand"
            >
              <option value="MANAGER">MANAGER</option>
              <option value="OPERATOR">OPERATOR</option>
              <option value="VIEWER">VIEWER</option>
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-4">
          {ALL_DOMAINS.map((d) => (
            <label key={d.key} className="flex items-center gap-2 text-xs font-medium text-ink">
              <input
                type="checkbox"
                checked={memberDomains.includes(d.key)}
                onChange={() => toggleDomain(d.key)}
                className="h-4 w-4 rounded accent-brand"
              />
              <span>{d.label}</span>
            </label>
          ))}
        </div>

        <div className="flex items-center gap-3">
          <button
            type="submit"
            className="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-brand-on transition-colors hover:bg-brand-hover"
          >
            ذخیره عضویت و دسترسی
          </button>
          {memberMsg && <span className="text-xs font-medium text-teal">{memberMsg}</span>}
        </div>
      </form>
    </div>
  );
}
