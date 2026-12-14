"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Primitives";
import { apiFetch } from "@/lib/api-client";

export function LogoutButton() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);

  async function handleLogout() {
    if (loading) return;
    setLoading(true);
    try {
      await apiFetch("/api/v1/auth/logout", { method: "POST" });
    } catch {
      // Redirect even if session already expired
    } finally {
      setLoading(false);
    }
    router.push("/login");
  }

  return (
    <Button
      type="button"
      variant="secondary"
      size="sm"
      loading={loading}
      onClick={() => void handleLogout()}
      className="hover:border-err/30 hover:bg-err-bg hover:text-err"
    >
      {loading ? "در حال خروج..." : "خروج"}
    </Button>
  );
}
