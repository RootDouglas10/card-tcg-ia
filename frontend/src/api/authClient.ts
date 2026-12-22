import type { TcgId } from "../theme/tcgThemes";

const BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, "") ||
  "http://localhost:8000";

export const AUTH_TOKEN_KEY = "card_tcg_auth_token";
export const AUTH_SESSION_KEY = "card_tcg_auth_session";
const PENDING_OAUTH_KEY = "card_tcg_pending_oauth";

export type SocialProvider = "google" | "microsoft" | "facebook" | "apple";

export interface AuthSession {
  userId: string;
  tcgId: TcgId;
  accessToken: string | null;
  provider?: SocialProvider | "local" | string;
}

export interface LoginPayload {
  identifier: string;
  password: string;
  rememberMe: boolean;
  tcgId: TcgId;
}

interface BackendAuthResponse {
  access_token?: string;
  token?: string;
  user_id?: string;
  username?: string;
  email?: string;
  id?: string;
  authorization_url?: string;
  auth_url?: string;
  redirect_url?: string;
  url?: string;
  detail?: unknown;
  message?: unknown;
}

interface PendingOAuthState {
  provider: SocialProvider;
  tcgId: TcgId;
  rememberMe: boolean;
}

function saveSession(session: AuthSession, rememberMe: boolean): void {
  const target = rememberMe ? window.localStorage : window.sessionStorage;
  const other = rememberMe ? window.sessionStorage : window.localStorage;
  other.removeItem(AUTH_TOKEN_KEY);
  other.removeItem(AUTH_SESSION_KEY);

  if (session.accessToken) {
    target.setItem(AUTH_TOKEN_KEY, session.accessToken);
  }
  target.setItem(AUTH_SESSION_KEY, JSON.stringify(session));
}

export function getStoredToken(): string | null {
  return (
    window.localStorage.getItem(AUTH_TOKEN_KEY) ||
    window.sessionStorage.getItem(AUTH_TOKEN_KEY)
  );
}

export function getStoredSession(): AuthSession | null {
  const raw =
    window.localStorage.getItem(AUTH_SESSION_KEY) ||
    window.sessionStorage.getItem(AUTH_SESSION_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthSession;
  } catch {
    return null;
  }
}

function extractUserId(data: BackendAuthResponse, fallback: string): string {
  return data.user_id || data.username || data.email || data.id || fallback;
}

function formatDetail(detail: unknown, fallback: string): string {
  if (Array.isArray(detail)) {
    const parts = detail.map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object" && "msg" in item) {
        const loc = Array.isArray((item as { loc?: unknown[] }).loc)
          ? (item as { loc: unknown[] }).loc.join(".")
          : "";
        const msg = String((item as { msg: unknown }).msg);
        return loc ? `${loc}: ${msg}` : msg;
      }
      return JSON.stringify(item);
    });
    return parts.join(" | ") || fallback;
  }
  if (detail && typeof detail === "object") {
    return JSON.stringify(detail);
  }
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  return fallback;
}

async function parseError(res: Response, fallback: string): Promise<string> {
  try {
    const errJson = (await res.json()) as BackendAuthResponse;
    if (errJson.detail !== undefined) {
      return formatDetail(errJson.detail, fallback);
    }
    if (errJson.message !== undefined) {
      return formatDetail(errJson.message, fallback);
    }
  } catch {
    const txt = await res.text().catch(() => "");
    if (txt.trim()) return txt;
  }
  return fallback;
}

function buildSessionFromResponse(
  data: BackendAuthResponse,
  tcgId: TcgId,
  provider: SocialProvider | "local",
  fallbackUserId: string
): AuthSession {
  return {
    userId: extractUserId(data, fallbackUserId),
    tcgId,
    accessToken: data.access_token || data.token || null,
    provider,
  };
}

export const authClient = {
  async login({ identifier, password, rememberMe, tcgId }: LoginPayload): Promise<AuthSession> {
    const cleanId = identifier.trim();
    const res = await fetch(`${BASE_URL}/api/v1/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        user_id: cleanId,
        username: cleanId,
        email: cleanId,
        password,
        tcg_id: tcgId,
        initial_tcg_id: tcgId,
        remember_me: rememberMe,
      }),
    });

    if (!res.ok) {
      throw new Error(await parseError(res, `Error ${res.status} al iniciar sesión.`));
    }

    const data = (await res.json()) as BackendAuthResponse;
    const session = buildSessionFromResponse(data, tcgId, "local", cleanId);
    saveSession(session, rememberMe);
    return session;
  },

  async requestPasswordReset(_identifier: string): Promise<string> {
    throw new Error(
      "La recuperación pública de contraseña aún no está habilitada en el backend (solo cambio autenticado en /api/v1/auth/me/password)."
    );
  },

  async startSocialLogin(
    provider: SocialProvider,
    tcgId: TcgId,
    rememberMe = true
  ): Promise<AuthSession | null> {
    const pending: PendingOAuthState = { provider, tcgId, rememberMe };
    window.sessionStorage.setItem(PENDING_OAUTH_KEY, JSON.stringify(pending));

    const callbackUrl = `${window.location.origin}${window.location.pathname}`;
    const startPostUrl = `${BASE_URL}/api/v1/auth/social/${provider}/start`;
    const startGetUrl = `${startPostUrl}?initial_tcg_id=${encodeURIComponent(
      tcgId
    )}&tcg_id=${encodeURIComponent(tcgId)}&redirect_uri=${encodeURIComponent(callbackUrl)}`;

    // 1) Intento principal POST con initial_tcg_id (requerido por FastAPI 422)
    let res = await fetch(startPostUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        initial_tcg_id: tcgId,
        tcg_id: tcgId,
        redirect_uri: callbackUrl,
        remember_me: rememberMe,
      }),
    });

    // 2) Respaldo GET solo si el endpoint rechaza POST con 405
    if (res.status === 405) {
      res = await fetch(startGetUrl, {
        method: "GET",
        headers: { Accept: "application/json" },
        redirect: "manual",
      });
    }

    if (res.type === "opaqueredirect" || (res.status >= 300 && res.status < 400)) {
      window.location.href = startGetUrl;
      return null;
    }

    if (!res.ok) {
      throw new Error(
        await parseError(
          res,
          `Error ${res.status} iniciando sesión con ${provider.toUpperCase()}.`
        )
      );
    }

    const contentType = res.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      const data = (await res.json()) as BackendAuthResponse;
      const targetUrl =
        data.authorization_url || data.auth_url || data.redirect_url || data.url;
      if (targetUrl) {
        window.location.href = targetUrl;
        return null;
      }
      if (data.access_token || data.token || data.user_id || data.username || data.email) {
        const session = buildSessionFromResponse(
          data,
          tcgId,
          provider,
          `${provider}_duelist`
        );
        saveSession(session, rememberMe);
        window.sessionStorage.removeItem(PENDING_OAUTH_KEY);
        return session;
      }
    }

    window.location.href = startGetUrl;
    return null;
  },

  async resolveOAuthCallbackFromUrl(): Promise<AuthSession | null> {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("access_token") || params.get("token");
    const userId = params.get("user_id") || params.get("username") || params.get("email");
    const code = params.get("code");
    const state = params.get("state");

    const rawPending = window.sessionStorage.getItem(PENDING_OAUTH_KEY);
    let pending: PendingOAuthState | null = null;
    if (rawPending) {
      try {
        pending = JSON.parse(rawPending) as PendingOAuthState;
      } catch {
        pending = null;
      }
    }

    const rawTcg = (params.get("tcg_id") as TcgId | null) || pending?.tcgId || null;
    const tcgId: TcgId =
      rawTcg && ["duel_monsters", "magic", "pokemon"].includes(rawTcg)
        ? rawTcg
        : "duel_monsters";

    const provider =
      (params.get("provider") as SocialProvider | null) || pending?.provider || "google";
    const rememberMe = pending?.rememberMe ?? true;

    if (token || userId) {
      const session: AuthSession = {
        userId: userId || `${provider}_duelist`,
        tcgId,
        accessToken: token,
        provider,
      };
      saveSession(session, rememberMe);
      window.sessionStorage.removeItem(PENDING_OAUTH_KEY);
      window.history.replaceState({}, document.title, window.location.pathname);
      return session;
    }

    if (code) {
      const callbackUrl = `${window.location.origin}${window.location.pathname}`;
      const callbackPostUrl = `${BASE_URL}/api/v1/auth/social/${provider}/callback`;
      const query = new URLSearchParams({
        code,
        ...(state ? { state } : {}),
        initial_tcg_id: tcgId,
      }).toString();

      let res = await fetch(callbackPostUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          code,
          state,
          initial_tcg_id: tcgId,
          tcg_id: tcgId,
          redirect_uri: callbackUrl,
        }),
      });

      if (res.status === 405) {
        res = await fetch(`${callbackPostUrl}?${query}`, {
          method: "GET",
          headers: { Accept: "application/json" },
        });
      }

      window.history.replaceState({}, document.title, window.location.pathname);
      window.sessionStorage.removeItem(PENDING_OAUTH_KEY);

      if (res.ok) {
        const data = (await res.json()) as BackendAuthResponse;
        const session = buildSessionFromResponse(
          data,
          tcgId,
          provider,
          `${provider}_duelist`
        );
        saveSession(session, rememberMe);
        return session;
      }
    }

    return null;
  },

  logout(): void {
    const token = getStoredToken();
    if (token) {
      void fetch(`${BASE_URL}/api/v1/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => {});
    }
    window.localStorage.removeItem(AUTH_TOKEN_KEY);
    window.localStorage.removeItem(AUTH_SESSION_KEY);
    window.sessionStorage.removeItem(AUTH_TOKEN_KEY);
    window.sessionStorage.removeItem(AUTH_SESSION_KEY);
    window.sessionStorage.removeItem(PENDING_OAUTH_KEY);
  },
};