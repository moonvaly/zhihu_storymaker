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

export function loginWithPassword(email: string, remember: boolean): DemoUser {
  const user: DemoUser = {
    email,
    name: "诗意的旅人",
    provider: "demo",
  };

  const storage = remember ? window.localStorage : window.sessionStorage;
  storage.setItem(AUTH_STORAGE_KEY, JSON.stringify(user));
  return user;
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
    provider: "zhihu",
  };
}

export async function logoutOAuthSession(): Promise<void> {
  await axios.post(buildBackendUrl("/api/oauth/logout"), undefined, {
    withCredentials: true,
  });
}
