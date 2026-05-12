import { BookOpen, Eye, Lock, Settings, User, UserCircle, Users } from "lucide-react";
import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import kanshan from "../assets/kanshan/kanshan.png";
import zhihuIcon from "../assets/kanshan/zhihu_icon.png";
import { beginZhihuOAuth, loginWithBackendPassword } from "../services/auth";

const bottomNav = [
  { id: "community", label: "社区广场", icon: Users },
  { id: "knowledge", label: "知识圈子", icon: BookOpen },
  { id: "profile", label: "个人空间", icon: UserCircle },
  { id: "settings", label: "设置与隐私", icon: Settings },
];

export function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(true);
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!email.trim() || !password.trim()) {
      setError("请输入账号和密码");
      return;
    }

    setError("");
    setIsSubmitting(true);

    try {
      await loginWithBackendPassword(email.trim(), password, rememberMe);
      navigate("/", { replace: true });
    } catch {
      setError("邮箱登录失败，请直接使用知乎登录");
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleZhihuLogin() {
    beginZhihuOAuth();
  }

  return (
    <main className="login-page">
      <div className="vine-border vine-border-left" aria-hidden="true" />
      <div className="vine-border vine-border-right" aria-hidden="true" />

      <div className="floating-notes" aria-hidden="true">
        {["♪", "♬", "✦", "📖", "♪", "✧"].map((item, index) => (
          <span key={`${item}-${index}`}>{item}</span>
        ))}
      </div>

      <section className="login-scene" aria-label="登录">
        <div className="brand-mark">
          <h1>吟游诗人</h1>
          <div className="brand-flourish" />
        </div>

        <div className="side-quote quote-left">知识是照亮心灵的微光。</div>
        <div className="side-quote quote-right">今日诗句 山高水远 书页间皆是风景。</div>

        <img className="bard-character" src={kanshan} alt="吟游诗人角色" />

        <form className="login-form" onSubmit={handleSubmit}>
          <label className="input-shell">
            <User aria-hidden="true" />
            <input
              autoComplete="username"
              placeholder="请输入账号/邮箱/手机号"
              type="text"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setError("");
              }}
            />
          </label>

          <label className="input-shell">
            <Lock aria-hidden="true" />
            <input
              autoComplete="current-password"
              placeholder="请输入密码"
              type="password"
              value={password}
              onChange={(event) => {
                setPassword(event.target.value);
                setError("");
              }}
            />
            <Eye aria-hidden="true" className="input-tail-icon" />
          </label>

          <div className="form-row">
            <button type="button" className="text-action">
              忘记密码?
            </button>
            <label className="remember-control">
              <span>记住我</span>
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(event) => setRememberMe(event.target.checked)}
              />
            </label>
          </div>

          {error ? <p className="form-error">{error}</p> : null}

          <button className="primary-login" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "登录中" : "登录"}
          </button>
        </form>

        <div className="oauth-area">
          <div className="oauth-divider">
            <span>其他登录方式</span>
          </div>
          <button className="zhihu-login" type="button" onClick={handleZhihuLogin} aria-label="知乎登录">
            <img src={zhihuIcon} alt="" />
          </button>
        </div>
      </section>

      <nav className="login-bottom-nav" aria-label="底部导航">
        {bottomNav.map((item) => {
          const Icon = item.icon;
          return (
            <button key={item.id} type="button">
              <Icon aria-hidden="true" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </main>
  );
}
