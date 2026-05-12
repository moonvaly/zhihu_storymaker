import axios from "axios";
import { buildZhihuAuthorizeUrl, zhihuOAuthConfig } from "../config/oauth";

export type DemoUser = {
  email: string;
  name: string;
  avatar?: string;
  provider: "demo" | "zhihu";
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
  window.location.assign(buildZhihuAuthorizeUrl());
}

export async function validateZhihuOAuthConfig(): Promise<boolean> {
  if (!zhihuOAuthConfig.appId) {
    return false;
  }

  await axios.get(zhihuOAuthConfig.authorizeUrl, {
    params: {
      app_id: zhihuOAuthConfig.appId,
      redirect_uri: zhihuOAuthConfig.redirectUri,
      response_type: "code",
    },
  });

  return true;
}
