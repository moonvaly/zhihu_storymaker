import { CheckCircle2, Copy, Home } from "lucide-react";
import { useMemo } from "react";
import { Link, useSearchParams } from "react-router-dom";

export function OAuthCallbackPage() {
  const [searchParams] = useSearchParams();
  const code = searchParams.get("code");
  const error = searchParams.get("error");

  const statusText = useMemo(() => {
    if (error) {
      return "知乎授权返回错误";
    }
    if (code) {
      return "已获取知乎授权码";
    }
    return "未检测到授权码";
  }, [code, error]);

  async function copyCode() {
    if (code) {
      await navigator.clipboard.writeText(code);
    }
  }

  return (
    <main className="callback-page">
      <section className="callback-panel">
        <CheckCircle2 aria-hidden="true" />
        <h1>{statusText}</h1>
        <p>
          第一阶段只完成授权跳转。后续需要由服务端使用 app_key 调用
          <code>/access_token</code> 换取 access_token。
        </p>
        {code ? (
          <div className="code-box">
            <code>{code}</code>
            <button type="button" onClick={copyCode} aria-label="复制授权码">
              <Copy />
            </button>
          </div>
        ) : null}
        {error ? <p className="form-error">{error}</p> : null}
        <Link className="callback-home" to="/login">
          <Home aria-hidden="true" />
          返回登录页
        </Link>
      </section>
    </main>
  );
}
