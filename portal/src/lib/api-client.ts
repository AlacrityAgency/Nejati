export interface ApiError {
  status: number;
  detail: string;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(path, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });

  if (res.status === 401) {
    if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
    throw { status: 401, detail: "UNAUTHENTICATED" } as ApiError;
  }

  if (res.status === 403) {
    const errBody = await res.json().catch(() => ({ detail: "FORBIDDEN" }));
    if (
      errBody.detail === "PASSWORD_CHANGE_REQUIRED" &&
      typeof window !== "undefined" &&
      !window.location.pathname.startsWith("/change-password")
    ) {
      window.location.href = "/change-password";
    }
    throw { status: 403, detail: errBody.detail || "FORBIDDEN" } as ApiError;
  }

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw { status: res.status, detail: errBody.detail || "API_ERROR" } as ApiError;
  }

  return (await res.json()) as T;
}
