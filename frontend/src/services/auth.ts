import axios from "axios";
import { buildBackendUrl } from "../config/oauth";

export type DemoUser = {
  email?: string;
  name: string;
  avatar?: string;
  provider: "demo" | "zhihu";
  uid?: number;
  headline?: string;
};

const AUTH_STORAGE_KEY = "zhihu_library_auth";

type PasswordLoginResponse = {
  authenticated: boolean;
  user?: {
    email?: string;
    fullname?: string;
  };
  error?: string;
};

export async function loginWithBackendPassword(
  email: string,
  password: string,
  remember: boolean,
): Promise<DemoUser> {
  const response = await axios.post<PasswordLoginResponse>(
    buildBackendUrl("/api/auth/password-login"),
    { email, password },
    { withCredentials: true },
  );

  if (!response.data.authenticated || !response.data.user) {
    throw new Error(response.data.error || "邮箱登录失败，请直接使用知乎登录");
  }

  const user: DemoUser = {
    email: response.data.user.email,
    name: response.data.user.fullname || response.data.user.email || "诗意的旅人",
    provider: "demo",
  };

  return saveAuthenticatedUser(user, remember);
}

export function saveAuthenticatedUser(user: DemoUser, remember = true): DemoUser {
  const storage = remember ? window.localStorage : window.sessionStorage;
  storage.setItem(AUTH_STORAGE_KEY, JSON.stringify(user));
  return user;
}

export function getCurrentUser(): DemoUser | null {
  const raw =
    window.localStorage.getItem(AUTH_STORAGE_KEY) ??
    window.sessionStorage.getItem(AUTH_STORAGE_KEY);

  if (!raw) {
    return null;
  }

  try {
    return JSON.parse(raw) as DemoUser;
  } catch {
    return null;
  }
}

export function logout(): void {
  window.localStorage.removeItem(AUTH_STORAGE_KEY);
  window.sessionStorage.removeItem(AUTH_STORAGE_KEY);
}

export function beginZhihuOAuth(): void {
  window.location.assign(buildBackendUrl("/api/oauth/authorize"));
}

type OAuthMeResponse = {
  authenticated: boolean;
  provider?: "password" | "zhihu";
  user?: {
    uid?: number;
    fullname?: string;
    headline?: string;
    avatar_path?: string;
    email?: string;
  };
};

export async function fetchOAuthUser(): Promise<DemoUser | null> {
  const response = await axios.get<OAuthMeResponse>(buildBackendUrl("/api/oauth/me"), {
    withCredentials: true,
  });

  if (!response.data.authenticated || !response.data.user) {
    return null;
  }

  const user = response.data.user;
  return {
    uid: user.uid,
    email: user.email,
    name: user.fullname || "知乎用户",
    avatar: user.avatar_path,
    headline: user.headline,
    provider: response.data.provider === "password" ? "demo" : "zhihu",
  };
}

export async function logoutOAuthSession(): Promise<void> {
  await axios.post(buildBackendUrl("/api/oauth/logout"), undefined, {
    withCredentials: true,
  });
}
