"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api-client";
import { formatPersianNumber } from "@/lib/rtl-helpers";
import {
  AlertTriangleIcon,
  CheckIcon,
  CopyIcon,
  LockIcon,
  RefreshIcon,
  ShieldIcon,
  UserIcon,
  XIcon,
} from "./Icons";
import {
  Badge,
  type BadgeTone,
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  Input,
  Select,
  StatusBanner,
} from "./ui/Primitives";

type RoleCode = "MANAGER" | "OPERATOR" | "VIEWER";

interface UserMembership {
  project_id: string;
  project_code?: string;
  project_title_fa?: string;
  role_code: RoleCode;
  allowed_domains: string[];
}

interface UserItem {
  user_id: string;
  username: string;
  is_system_admin: boolean;
  is_active: boolean;
  must_change_password: boolean;
  session_epoch: number;
  memberships?: UserMembership[];
}

interface AdminProjectItem {
  project_id: string;
  project_code: string;
  project_title_fa: string;
  is_active?: boolean;
}

interface AuditLogEntry {
  audit_id?: string;
  actor_user_id?: string;
  actor_username?: string;
  target_user_id?: string | null;
  target_username?: string | null;
  project_id?: string | null;
  project_code?: string | null;
  action_type: string;
  metadata_json?: Record<string, unknown> | null;
  created_at: string;
}

const ROLE_LABELS: Record<RoleCode, { label: string; tone: BadgeTone }> = {
  MANAGER: { label: "مدیر پروژه", tone: "ai" },
  OPERATOR: { label: "اپراتور", tone: "info" },
  VIEWER: { label: "مشاهده‌گر", tone: "neutral" },
};

const ALL_DOMAINS = [
  { key: "4D_PLANNING", label: "برنامه‌ریزی و زمان‌بندی" },
  { key: "5D_COST", label: "هزینه و بودجه" },
  { key: "PROCUREMENT", label: "تدارکات" },
  { key: "CONTRACTS_DOCS", label: "قرارداد و اسناد" },
];

type BannerState = {
  tone: "ok" | "warn" | "err" | "info";
  text: string;
};

function formatAuditTime(val: string): string {
  if (!val) return "—";
  try {
    const dt = new Date(val);
    if (Number.isNaN(dt.getTime())) return val;
    return new Intl.DateTimeFormat("fa-IR", {
      dateStyle: "short",
      timeStyle: "medium",
    }).format(dt);
  } catch {
    return val;
  }
}

export function AdminIamTab() {
  const [users, setUsers] = useState<UserItem[]>([]);
  const [projects, setProjects] = useState<AdminProjectItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [loadingAudits, setLoadingAudits] = useState(false);

  const [newUsername, setNewUsername] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [creating, setCreating] = useState(false);
  const [busyUserId, setBusyUserId] = useState<string | null>(null);
  const [confirmDisableUser, setConfirmDisableUser] = useState<UserItem | null>(null);

  const [oneTimeModalPw, setOneTimeModalPw] = useState<string | null>(null);
  const [copiedPw, setCopiedPw] = useState(false);
  const pwDialogRef = useRef<HTMLDialogElement>(null);

  const [memberUserId, setMemberUserId] = useState("");
  const [memberProjectId, setMemberProjectId] = useState("");
  const [memberRole, setMemberRole] = useState<RoleCode>("OPERATOR");
  const [memberDomains, setMemberDomains] = useState<string[]>(ALL_DOMAINS.map((d) => d.key));
  const [savingMembership, setSavingMembership] = useState(false);

  const [banner, setBanner] = useState<BannerState | null>(null);
  const [memberBanner, setMemberBanner] = useState<BannerState | null>(null);

  const loadAuditLogs = useCallback(async () => {
    setLoadingAudits(true);
    try {
      const res = await apiFetch<{ items?: AuditLogEntry[] } | AuditLogEntry[]>(
        "/api/v1/admin/audit-logs"
      );
      setAuditLogs(Array.isArray(res) ? res : res.items || []);
    } catch {
      setAuditLogs([]);
    } finally {
      setLoadingAudits(false);
    }
  }, []);

  const loadUsersAndProjects = useCallback(async () => {
    const [usersRes, projRes] = await Promise.allSettled([
      apiFetch<UserItem[]>("/api/v1/admin/users"),
      apiFetch<{ items?: AdminProjectItem[] } | AdminProjectItem[]>("/api/v1/admin/projects"),
    ]);

    if (usersRes.status === "fulfilled") {
      setUsers(usersRes.value);
    } else {
      setUsers([]);
      setBanner({ tone: "err", text: "دریافت فهرست کاربران با خطا مواجه شد." });
    }

    if (projRes.status === "fulfilled") {
      const list = Array.isArray(projRes.value)
        ? projRes.value
        : projRes.value.items || [];
      setProjects(list);
      if (list.length > 0) {
        setMemberProjectId((prev) => prev || list[0].project_id);
      }
    }
  }, []);

  useEffect(() => {
    void loadUsersAndProjects();
    void loadAuditLogs();
  }, [loadUsersAndProjects, loadAuditLogs]);

  useEffect(() => {
    if (!memberUserId || !memberProjectId) return;
    const targetUser = users.find((u) => u.user_id === memberUserId);
    const existing = targetUser?.memberships?.find((m) => m.project_id === memberProjectId);
    if (existing) {
      setMemberRole(existing.role_code);
      setMemberDomains(
        existing.allowed_domains.length > 0
          ? existing.allowed_domains
          : ALL_DOMAINS.map((d) => d.key)
      );
    }
  }, [memberUserId, memberProjectId, users]);

  useEffect(() => {
    const dialog = pwDialogRef.current;
    if (!dialog) return;
    if (oneTimeModalPw && !dialog.open) {
      setCopiedPw(false);
      dialog.showModal();
    } else if (!oneTimeModalPw && dialog.open) {
      dialog.close();
    }
  }, [oneTimeModalPw]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setCreating(true);
    setBanner(null);
    try {
      const res = await apiFetch<{ one_time_temp_password: string }>("/api/v1/admin/users", {
        method: "POST",
        body: JSON.stringify({ username: newUsername.trim(), is_system_admin: isAdmin }),
      });
      setOneTimeModalPw(res.one_time_temp_password);
      setNewUsername("");
      setIsAdmin(false);
      setBanner({ tone: "ok", text: "کاربر جدید با موفقیت ایجاد شد." });
      await Promise.all([loadUsersAndProjects(), loadAuditLogs()]);
    } catch {
      setBanner({
        tone: "err",
        text: "خطا در ایجاد کاربر جدید. ممکن است نام کاربری تکراری یا نامعتبر باشد.",
      });
    } finally {
      setCreating(false);
    }
  }

  async function handleResetPassword(user: UserItem) {
    setBusyUserId(user.user_id);
    setBanner(null);
    try {
      const res = await apiFetch<{ one_time_temp_password: string }>(
        `/api/v1/admin/users/${user.user_id}/reset-password`,
        { method: "POST" }
      );
      setOneTimeModalPw(res.one_time_temp_password);
      setBanner({
        tone: "ok",
        text: `رمز موقت جدید برای «${user.username}» صادر و نشست‌های قبلی لغو شد.`,
      });
      await Promise.all([loadUsersAndProjects(), loadAuditLogs()]);
    } catch {
      setBanner({ tone: "err", text: "بازنشانی رمز عبور با خطا مواجه شد." });
    } finally {
      setBusyUserId(null);
    }
  }

  async function handleRevokeSessions(user: UserItem) {
    setBusyUserId(user.user_id);
    setBanner(null);
    try {
      await apiFetch(`/api/v1/admin/users/${user.user_id}/revoke-sessions`, {
        method: "POST",
      });
      setBanner({
        tone: "ok",
        text: `تمام نشست‌های فعال «${user.username}» فوراً لغو شد.`,
      });
      await Promise.all([loadUsersAndProjects(), loadAuditLogs()]);
    } catch {
      setBanner({ tone: "err", text: "لغو نشست‌های فعال کاربر با خطا مواجه شد." });
    } finally {
      setBusyUserId(null);
    }
  }

  async function handleEnableUser(user: UserItem) {
    setBusyUserId(user.user_id);
    setBanner(null);
    try {
      await apiFetch(`/api/v1/admin/users/${user.user_id}/enable`, {
        method: "POST",
      });
      setBanner({
        tone: "ok",
        text: `حساب کاربری «${user.username}» دوباره فعال شد.`,
      });
      await Promise.all([loadUsersAndProjects(), loadAuditLogs()]);
    } catch {
      setBanner({ tone: "err", text: "فعال‌سازی حساب کاربری با خطا مواجه شد." });
    } finally {
      setBusyUserId(null);
    }
  }

  async function executeDisable(user: UserItem) {
    setBusyUserId(user.user_id);
    setBanner(null);
    try {
      await apiFetch(`/api/v1/admin/users/${user.user_id}/disable`, { method: "POST" });
      setBanner({
        tone: "ok",
        text: `حساب «${user.username}» غیرفعال شد و تمام نشست‌های فعال آن قطع گردید.`,
      });
      await Promise.all([loadUsersAndProjects(), loadAuditLogs()]);
    } catch {
      setBanner({ tone: "err", text: "غیرفعال‌سازی حساب با خطا مواجه شد." });
    } finally {
      setBusyUserId(null);
      setConfirmDisableUser(null);
    }
  }

  function toggleDomain(domainKey: string) {
    setMemberDomains((prev) =>
      prev.includes(domainKey) ? prev.filter((d) => d !== domainKey) : [...prev, domainKey]
    );
  }

  async function handleUpdateMembership(e: React.FormEvent) {
    e.preventDefault();
    if (!memberUserId || !memberProjectId) return;
    setSavingMembership(true);
    setMemberBanner(null);

    const targetUser = users.find((u) => u.user_id === memberUserId);
    const otherMemberships = (targetUser?.memberships || [])
      .filter((m) => m.project_id !== memberProjectId)
      .map((m) => ({
        project_id: m.project_id,
        role_code: m.role_code,
        allowed_domains: m.allowed_domains,
      }));

    try {
      await apiFetch(`/api/v1/admin/users/${memberUserId}/memberships`, {
        method: "PUT",
        body: JSON.stringify({
          memberships: [
            ...otherMemberships,
            {
              project_id: memberProjectId,
              role_code: memberRole,
              allowed_domains: memberDomains,
            },
          ],
        }),
      });
      setMemberBanner({
        tone: "ok",
        text: `عضویت پروژه با نقش «${ROLE_LABELS[memberRole].label}» بدون حذف سایر پروژه‌های کاربر ذخیره شد.`,
      });
      await Promise.all([loadUsersAndProjects(), loadAuditLogs()]);
    } catch {
      setMemberBanner({ tone: "err", text: "خطا در به‌روزرسانی عضویت پروژه." });
    } finally {
      setSavingMembership(false);
    }
  }

  async function handleRemoveMembership(user: UserItem, projectIdToRemove: string) {
    setBusyUserId(user.user_id);
    setBanner(null);
    const remaining = (user.memberships || [])
      .filter((m) => m.project_id !== projectIdToRemove)
      .map((m) => ({
        project_id: m.project_id,
        role_code: m.role_code,
        allowed_domains: m.allowed_domains,
      }));

    try {
      await apiFetch(`/api/v1/admin/users/${user.user_id}/memberships`, {
        method: "PUT",
        body: JSON.stringify({ memberships: remaining }),
      });
      setBanner({
        tone: "ok",
        text: `عضویت پروژه از حساب «${user.username}» حذف و نشست‌ها به‌روزرسانی شد.`,
      });
      await Promise.all([loadUsersAndProjects(), loadAuditLogs()]);
    } catch {
      setBanner({ tone: "err", text: "خطا در حذف عضویت پروژه." });
    } finally {
      setBusyUserId(null);
    }
  }

  async function handleCopyTempPw() {
    if (!oneTimeModalPw) return;
    try {
      await navigator.clipboard?.writeText(oneTimeModalPw);
      setCopiedPw(true);
      window.setTimeout(() => setCopiedPw(false), 2000);
    } catch {
      // Clipboard blocked in non-secure contexts
    }
  }

  const activeCount = users.filter((u) => u.is_active).length;

  function resolveProjectLabel(pid?: string | null, pcode?: string | null): string {
    if (pcode) return pcode;
    if (!pid) return "—";
    const found = projects.find((p) => p.project_id === pid);
    return found ? `${found.project_title_fa} (${found.project_code})` : pid;
  }

  return (
    <div className="space-y-5">
      {banner && (
        <StatusBanner
          tone={banner.tone}
          message={banner.text}
          onDismiss={() => setBanner(null)}
        />
      )}

      {/* فرم ساخت کاربر */}
      <Card className="p-5">
        <form onSubmit={handleCreate} className="flex flex-wrap items-end gap-4">
          <div className="min-w-[220px] flex-1">
            <label htmlFor="iam-username" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              نام کاربری جدید
            </label>
            <Input
              id="iam-username"
              type="text"
              required
              value={newUsername}
              onChange={(e) => setNewUsername(e.target.value)}
              placeholder="مثلاً: ali.rezaei"
              className="ltr-island h-9 text-xs"
            />
          </div>

          <label className="flex h-9 cursor-pointer items-center gap-2 rounded-xl border border-line bg-subtle/60 px-3 text-xs font-medium text-ink">
            <input
              type="checkbox"
              checked={isAdmin}
              onChange={(e) => setIsAdmin(e.target.checked)}
              className="h-4 w-4 rounded accent-brand"
            />
            <span>مدیر سامانه</span>
          </label>

          <Button
            type="submit"
            variant="primary"
            size="md"
            loading={creating}
            icon={<UserIcon className="h-3.5 w-3.5" />}
          >
            ساخت کاربر
          </Button>
        </form>
      </Card>

      {/* جدول کاربران */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-3.5">
          <div className="flex items-center gap-2">
            <ShieldIcon className="h-4 w-4 text-ink-secondary" />
            <h2 className="text-sm font-bold text-ink">کاربران، عضویت‌ها و نشست‌ها</h2>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone="neutral" className="metric-num">
              کل: {formatPersianNumber(users.length)}
            </Badge>
            <Badge tone="ok" dot className="metric-num">
              فعال: {formatPersianNumber(activeCount)}
            </Badge>
          </div>
        </div>

        {users.length === 0 ? (
          <div className="p-5">
            <EmptyState
              icon={<UserIcon className="h-5 w-5 text-ink-muted" />}
              title="کاربری ثبت نشده است"
              description="از فرم بالا برای ایجاد نخستین حساب کاربری استفاده کنید."
              className="py-8"
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-start text-xs">
              <thead className="border-b border-line bg-subtle font-semibold text-ink-secondary">
                <tr>
                  <th className="px-4 py-2.5 text-start">نام کاربری</th>
                  <th className="px-4 py-2.5 text-start">نقش سیستمی</th>
                  <th className="px-4 py-2.5 text-start">عضویت پروژه‌ها</th>
                  <th className="px-4 py-2.5 text-start">وضعیت</th>
                  <th className="px-4 py-2.5 text-start">تغییر رمز</th>
                  <th className="px-4 py-2.5 text-start">عملیات</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                {users.map((u) => {
                  const isBusy = busyUserId === u.user_id;
                  const memberships = u.memberships || [];
                  return (
                    <tr key={u.user_id} className="transition-colors hover:bg-subtle/60">
                      <td className="px-4 py-3">
                        <span className="ltr-island inline-block font-mono font-medium text-ink">
                          {u.username}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        {u.is_system_admin ? (
                          <Badge tone="ai">مدیر سامانه</Badge>
                        ) : (
                          <Badge tone="neutral">کاربر پروژه</Badge>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        {memberships.length === 0 ? (
                          <span className="text-ink-muted">—</span>
                        ) : (
                          <div className="flex flex-wrap gap-1.5">
                            {memberships.map((m) => {
                              const roleMeta = ROLE_LABELS[m.role_code] || {
                                label: m.role_code,
                                tone: "neutral" as BadgeTone,
                              };
                              const codeLabel =
                                m.project_code ||
                                projects.find((p) => p.project_id === m.project_id)?.project_code ||
                                m.project_id;
                              return (
                                <span
                                  key={m.project_id}
                                  className="inline-flex items-center gap-1 rounded-full border border-line bg-subtle px-2 py-0.5 text-[11px]"
                                >
                                  <span className="ltr-island font-mono font-medium text-ink">
                                    {codeLabel}
                                  </span>
                                  <Badge tone={roleMeta.tone}>{roleMeta.label}</Badge>
                                  <button
                                    type="button"
                                    disabled={isBusy}
                                    onClick={() => void handleRemoveMembership(u, m.project_id)}
                                    title={`حذف عضویت ${codeLabel}`}
                                    aria-label={`حذف عضویت ${codeLabel}`}
                                    className="cursor-pointer rounded-full p-0.5 text-ink-muted transition-colors hover:bg-err-bg hover:text-err disabled:opacity-50"
                                  >
                                    <XIcon className="h-3 w-3" />
                                  </button>
                                </span>
                              );
                            })}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <Badge tone={u.is_active ? "ok" : "err"} dot>
                          {u.is_active ? "فعال" : "غیرفعال"}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-ink-secondary">
                        {u.must_change_password ? (
                          <Badge tone="warn">الزامی</Badge>
                        ) : (
                          <span>عادی</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Button
                            variant="secondary"
                            size="xs"
                            loading={isBusy}
                            disabled={isBusy}
                            onClick={() => void handleResetPassword(u)}
                            icon={<LockIcon className="h-3 w-3" />}
                          >
                            بازنشانی رمز
                          </Button>
                          <Button
                            variant="secondary"
                            size="xs"
                            disabled={!u.is_active || isBusy}
                            onClick={() => void handleRevokeSessions(u)}
                          >
                            لغو نشست‌های فعال
                          </Button>
                          {u.is_active ? (
                            <Button
                              variant="danger"
                              size="xs"
                              disabled={isBusy}
                              onClick={() => setConfirmDisableUser(u)}
                            >
                              غیرفعال‌سازی
                            </Button>
                          ) : (
                            <Button
                              variant="success"
                              size="xs"
                              disabled={isBusy}
                              onClick={() => void handleEnableUser(u)}
                            >
                              فعال‌سازی
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* فرم تخصیص نقش و حوزه‌های RLS پروژه */}
      <Card className="p-5">
        <form onSubmit={handleUpdateMembership} className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-ink">تخصیص یا ویرایش عضویت و حوزه‌های دسترسی</h3>
              <p className="mt-0.5 text-[11px] text-ink-muted">
                عضویت پروژه انتخاب‌شده با حفظ عضویت‌های سایر پروژه‌های کاربر ذخیره می‌شود.
              </p>
            </div>
            <Badge tone={ROLE_LABELS[memberRole].tone}>{ROLE_LABELS[memberRole].label}</Badge>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="member-user" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                کاربر
              </label>
              <Select
                id="member-user"
                required
                value={memberUserId}
                onChange={(e) => setMemberUserId(e.target.value)}
                className="h-9 text-xs"
              >
                <option value="">انتخاب کاربر...</option>
                {users.map((u) => (
                  <option key={u.user_id} value={u.user_id}>
                    {u.username}
                  </option>
                ))}
              </Select>
            </div>

            <div>
              <label htmlFor="member-project" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                پروژه
              </label>
              <Select
                id="member-project"
                required
                value={memberProjectId}
                onChange={(e) => setMemberProjectId(e.target.value)}
                className="h-9 text-xs"
              >
                <option value="">انتخاب پروژه...</option>
                {projects.map((p) => (
                  <option key={p.project_id} value={p.project_id}>
                    {p.project_title_fa} ({p.project_code})
                  </option>
                ))}
              </Select>
            </div>

            <div>
              <label htmlFor="member-role" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                نقش
              </label>
              <Select
                id="member-role"
                value={memberRole}
                onChange={(e) => setMemberRole(e.target.value as RoleCode)}
                className="h-9 text-xs"
              >
                <option value="MANAGER">مدیر پروژه (MANAGER)</option>
                <option value="OPERATOR">اپراتور (OPERATOR)</option>
                <option value="VIEWER">مشاهده‌گر (VIEWER)</option>
              </Select>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {ALL_DOMAINS.map((d) => (
              <label
                key={d.key}
                className="flex cursor-pointer items-center gap-2 rounded-xl border border-line bg-subtle/50 px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:border-line-strong"
              >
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

          {memberBanner && (
            <StatusBanner
              tone={memberBanner.tone}
              message={memberBanner.text}
              onDismiss={() => setMemberBanner(null)}
            />
          )}

          <div className="flex items-center gap-3">
            <Button
              type="submit"
              variant="primary"
              size="md"
              loading={savingMembership}
              disabled={!memberUserId || !memberProjectId}
            >
              ذخیره عضویت و دسترسی
            </Button>
          </div>
        </form>
      </Card>

      {/* گزارش ممیزی حساب‌ها و دسترسی‌ها */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-3.5">
          <div className="flex items-center gap-2">
            <ShieldIcon className="h-4 w-4 text-teal" />
            <h3 className="text-sm font-bold text-ink">گزارش ممیزی حساب‌ها و دسترسی‌ها</h3>
            <Badge tone="neutral" className="metric-num">
              {formatPersianNumber(auditLogs.length)} رویداد
            </Badge>
          </div>
          <Button
            size="xs"
            variant="secondary"
            disabled={loadingAudits}
            onClick={() => void loadAuditLogs()}
            icon={<RefreshIcon className={`h-3.5 w-3.5 ${loadingAudits ? "animate-spin" : ""}`} />}
          >
            به‌روزرسانی
          </Button>
        </div>

        {auditLogs.length === 0 ? (
          <div className="p-5">
            <EmptyState
              icon={<ShieldIcon className="h-5 w-5 text-ink-muted" />}
              title="رویداد ممیزی ثبت نشده است"
              description="تمام عملیات ایجاد کاربر، تغییر نقش، بازنشانی رمز، لغو نشست و تغییرات بودجه در این جدول ثبت می‌شوند."
              className="py-7"
            />
          </div>
        ) : (
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-start text-xs">
              <thead className="sticky top-0 border-b border-line bg-subtle font-semibold text-ink-secondary">
                <tr>
                  <th className="px-4 py-2.5 text-start">زمان</th>
                  <th className="px-4 py-2.5 text-start">نوع رویداد</th>
                  <th className="px-4 py-2.5 text-start">انجام‌دهنده</th>
                  <th className="px-4 py-2.5 text-start">کاربر هدف</th>
                  <th className="px-4 py-2.5 text-start">پروژه</th>
                  <th className="px-4 py-2.5 text-start">جزئیات</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                {auditLogs.map((log, idx) => (
                  <tr key={log.audit_id || `${log.created_at}-${idx}`} className="hover:bg-subtle/50">
                    <td className="metric-num whitespace-nowrap px-4 py-2.5 text-ink-secondary">
                      {formatAuditTime(log.created_at)}
                    </td>
                    <td className="px-4 py-2.5">
                      <Badge tone="neutral" className="ltr-island font-mono">
                        {log.action_type}
                      </Badge>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[11px] text-ink" dir="ltr">
                      {log.actor_username || log.actor_user_id || "—"}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[11px] text-ink-secondary" dir="ltr">
                      {log.target_username || log.target_user_id || "—"}
                    </td>
                    <td className="px-4 py-2.5 text-ink-secondary">
                      {resolveProjectLabel(log.project_id, log.project_code)}
                    </td>
                    <td className="px-4 py-2.5">
                      <code className="ltr-island block max-w-xs truncate font-mono text-[10.5px] text-ink-muted">
                        {log.metadata_json ? JSON.stringify(log.metadata_json) : "—"}
                      </code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* مودال رمز موقت یک‌بارمصرف */}
      <dialog
        ref={pwDialogRef}
        onClose={() => setOneTimeModalPw(null)}
        onClick={(e) => {
          if (e.target === pwDialogRef.current) setOneTimeModalPw(null);
        }}
        className="animate-modal-in m-auto w-[min(92vw,440px)] rounded-2xl border border-line-strong bg-surface p-0 text-ink shadow-modal"
      >
        <div className="p-5">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-warn-bg text-warn">
                <AlertTriangleIcon className="h-4.5 w-4.5" />
              </span>
              <div>
                <h3 className="text-sm font-bold text-ink">رمز موقت یک‌بارمصرف</h3>
                <p className="text-[11px] text-ink-muted">فقط یک‌بار نمایش داده می‌شود</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOneTimeModalPw(null)}
              aria-label="بستن"
              className="cursor-pointer rounded-lg p-1.5 text-ink-muted transition-colors hover:bg-subtle hover:text-ink"
            >
              <XIcon className="h-4 w-4" />
            </button>
          </div>

          <p className="mt-3 text-xs leading-6 text-ink-secondary">
            این رمز عبور پس از بستن پنجره قابل بازیابی نخواهد بود. لطفاً آن را کپی کرده و در اختیار کاربر قرار دهید.
          </p>

          <div className="mt-4 flex items-center justify-between gap-2 rounded-xl border border-line bg-subtle p-3">
            <code className="ltr-island select-all font-mono text-sm font-bold text-ink">
              {oneTimeModalPw}
            </code>
            <Button
              variant={copiedPw ? "success" : "secondary"}
              size="xs"
              onClick={() => void handleCopyTempPw()}
              icon={copiedPw ? <CheckIcon className="h-3.5 w-3.5" /> : <CopyIcon className="h-3.5 w-3.5" />}
            >
              {copiedPw ? "کپی شد" : "کپی رمز"}
            </Button>
          </div>

          <div className="mt-5 flex justify-end">
            <Button variant="primary" size="sm" onClick={() => setOneTimeModalPw(null)}>
              متوجه شدم، بستن
            </Button>
          </div>
        </div>
      </dialog>

      {/* تایید قطع نشست و غیرفعال‌سازی */}
      <ConfirmDialog
        open={confirmDisableUser !== null}
        title="قطع نشست و غیرفعال‌سازی کاربر"
        description={
          confirmDisableUser
            ? `آیا از غیرفعال‌سازی حساب «${confirmDisableUser.username}» و ابطال فوری تمام نشست‌های فعال آن اطمینان دارید؟`
            : ""
        }
        confirmLabel="قطع نشست و غیرفعال‌سازی"
        tone="danger"
        loading={busyUserId !== null}
        onConfirm={() => {
          if (confirmDisableUser) void executeDisable(confirmDisableUser);
        }}
        onCancel={() => {
          if (busyUserId === null) setConfirmDisableUser(null);
        }}
      />
    </div>
  );
}
