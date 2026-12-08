"use client";

import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api-client";

export function LogoutButton() {
  const router = useRouter();

  async function handleLogout() {
    try {
      await apiFetch("/api/v1/auth/logout", { method: "POST" });
    } catch {
      // Redirect even if session already expired
    }
    router.push("/login");
  }

  return (
    <button
      type="button"
      onClick={() => void handleLogout()}
      className="rounded-lg border border-err/30 bg-err-bg px-2.5 py-1.5 text-xs font-medium text-err transition-colors hover:opacity-90"
    >
      خروج
    </button>
  );
}
