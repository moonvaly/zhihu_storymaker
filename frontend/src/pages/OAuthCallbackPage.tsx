import { AlertCircle, CheckCircle2, Home, Loader2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { fetchOAuthUser, saveAuthenticatedUser } from "../services/auth";

export function OAuthCallbackPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const status = searchParams.get("status");
  const message = searchParams.get("message");
  const error = searchParams.get("error");
  const [localError, setLocalError] = useState("");

  const statusText = useMemo(() => {
    if (status === "success") {
      return "知乎登录成功";
    }
    if (status === "error" || error) {
      return "知乎登录失败";
    }
    return "正在确认知乎登录状态";
  }, [error, status]);

  useEffect(() => {
    if (status !== "success") {
      return;
    }

    let active = true;

    async function syncOAuthUser() {
      try {
        const user = await fetchOAuthUser();
        if (!active) {
          return;
        }

        if (!user) {
          setLocalError("后端未返回有效的知乎用户信息");
          return;
        }

        saveAuthenticatedUser(user, true);
        navigate("/", { replace: true });
      } catch {
        if (active) {
          setLocalError("无法读取后端登录态，请确认 Flask 服务和 CORS 配置");
        }
      }
    }

    void syncOAuthUser();

    return () => {
      active = false;
    };
  }, [navigate, status]);

  const isError = status === "error" || Boolean(error) || Boolean(localError);

  return (
    <main className="callback-page">
      <section className="callback-panel">
        {status === "success" && !localError ? (
          <CheckCircle2 aria-hidden="true" />
        ) : isError ? (
          <AlertCircle aria-hidden="true" />
        ) : (
          <Loader2 aria-hidden="true" className="spin-icon" />
        )}
        <h1>{statusText}</h1>
        <p>
          {status === "success"
            ? "正在同步后端登录态，完成后将自动进入首页。"
            : "后端会接收知乎回调、换取 access_token，并通过签名 Cookie 保存登录态。"}
        </p>
        {message ? <p className="form-error">{message}</p> : null}
        {error ? <p className="form-error">{error}</p> : null}
        {localError ? <p className="form-error">{localError}</p> : null}
        <Link className="callback-home" to="/login">
          <Home aria-hidden="true" />
          返回登录页
        </Link>
      </section>
    </main>
  );
}
