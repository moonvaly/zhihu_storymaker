const defaultRedirectUri =
  typeof window === "undefined"
    ? "http://localhost:5173/oauth/callback"
    : `${window.location.origin}/oauth/callback`;

export const zhihuOAuthConfig = {
  appId: import.meta.env.VITE_ZHIHU_APP_ID ?? "",
  redirectUri: import.meta.env.VITE_ZHIHU_REDIRECT_URI ?? defaultRedirectUri,
  authorizeUrl:
    import.meta.env.VITE_ZHIHU_AUTHORIZE_URL ?? "https://openapi.zhihu.com/authorize",
};

export function buildZhihuAuthorizeUrl(): string {
  const url = new URL(zhihuOAuthConfig.authorizeUrl);
  url.searchParams.set("redirect_uri", zhihuOAuthConfig.redirectUri);
  url.searchParams.set("app_id", zhihuOAuthConfig.appId);
  url.searchParams.set("response_type", "code");
  return url.toString();
}
