const API_BASE = "/api/v1";

let authToken: string | null = null;

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function setAuthToken(token: string) {
  authToken = token;
}

export async function initAuth(): Promise<void> {
  const directToken = process.env.NEXT_PUBLIC_API_TOKEN;
  if (directToken) {
    authToken = directToken;
    return;
  }

  const devUser = process.env.NEXT_PUBLIC_DEV_USER;
  const devPassword = process.env.NEXT_PUBLIC_DEV_PASSWORD;
  if (devUser && devPassword) {
    try {
      const body = new URLSearchParams({
        username: devUser,
        password: devPassword,
      });
      const res = await fetch(`${API_BASE}/auth/token`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: body.toString(),
      });
      if (res.ok) {
        const data = await res.json();
        authToken = data.access_token;
      }
    } catch {
      // Auth unavailable - continue without token
    }
  }
}

export async function apiClient<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options?.headers as Record<string, string> | undefined),
  };

  if (authToken) {
    headers["Authorization"] = `Bearer ${authToken}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  if (!res.ok) {
    let message: string;
    try {
      const errorBody = await res.json();
      message = errorBody.detail || errorBody.message || res.statusText;
    } catch {
      message = res.statusText;
    }
    throw new ApiError(res.status, message);
  }

  return res.json();
}
