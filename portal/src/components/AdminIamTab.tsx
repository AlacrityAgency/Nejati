"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api-client";

interface UserItem {
  user_id: string;
  username: string;
  is_system_admin: boolean;
  is_active: boolean;
  must_change_password: boolean;
  session_epoch: number;
}

export function AdminIamTab() {
  const [users, setUsers] = useState<UserItem[]>([]);
  const [newUsername, setNewUsername] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [oneTimeModalPw, setOneTimeModalPw] = useState<string | null>(null);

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

  return (
    <div className="space-y-6">
      <form onSubmit={handleCreate} className="flex flex-wrap items-end gap-3 rounded-xl border bg-white p-4">
        <div>
          <label className="mb-1 block text-xs font-medium">نام کاربری جدید</label>
          <input
            type="text"
            required
            dir="ltr"
            value={newUsername}
            onChange={(e) => setNewUsername(e.target.value)}
            className="rounded-lg border px-3 py-1.5 text-sm"
          />
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={isAdmin} onChange={(e) => setIsAdmin(e.target.checked)} />
          مدیر سامانه (System Admin)
        </label>
        <button type="submit" className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700">
          ساخت کاربر با رمز موقت
        </button>
      </form>

      {/* One-time temp password modal (never cached/retrievable after close) */}
      {oneTimeModalPw && (
        <div className="rounded-xl border-2 border-amber-400 bg-amber-50 p-4">
          <h3 className="font-bold text-amber-900">رمز موقت یک‌بارمصرف (فقط یک بار نمایش داده می‌شود)</h3>
          <p className="mt-1 text-xs text-amber-800">
            این رمز پس از بستن پنجره دیگر قابل مشاهده یا بازیابی نخواهد بود.
          </p>
          <div className="my-2 flex items-center gap-3">
            <code className="rounded bg-white px-3 py-1.5 font-mono text-base font-bold" dir="ltr">
              {oneTimeModalPw}
            </code>
            <button
              type="button"
              onClick={() => setOneTimeModalPw(null)}
              className="rounded bg-slate-800 px-3 py-1 text-xs text-white"
            >
              بستن و پاک‌سازی
            </button>
          </div>
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border bg-white">
        <table className="w-full text-right text-sm">
          <thead className="bg-slate-50 text-xs font-bold">
            <tr>
              <th className="px-4 py-2.5">نام کاربری</th>
              <th className="px-4 py-2.5">وضعیت</th>
              <th className="px-4 py-2.5">تغییر رمز اجباری</th>
              <th className="px-4 py-2.5">عملیات فوری</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {users.map((u) => (
              <tr key={u.user_id}>
                <td className="px-4 py-2 font-mono text-xs">{u.username}</td>
                <td className="px-4 py-2 text-xs">{u.is_active ? "فعال" : "غیرفعال"}</td>
                <td className="px-4 py-2 text-xs">{u.must_change_password ? "بله" : "خیر"}</td>
                <td className="flex gap-2 px-4 py-2">
                  <button
                    type="button"
                    onClick={() => handleResetPassword(u.user_id)}
                    className="rounded border px-2.5 py-1 text-xs hover:bg-slate-50"
                  >
                    بازنشانی رمز
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDisable(u.user_id)}
                    className="rounded bg-red-600 px-2.5 py-1 text-xs text-white hover:bg-red-700"
                  >
                    غیرفعال‌سازی و قطع نشست
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
