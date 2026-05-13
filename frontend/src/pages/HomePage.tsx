import { Bell, Crown, Home, LogOut, Mail, Settings } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import mapImage from "../assets/map/map.jpg";
import { DemoUser, getCurrentUser, logout, logoutOAuthSession } from "../services/auth";

const navItems = [
  { id: "home", label: "首页", icon: Home },
  { id: "bag", label: "背包", icon: Mail },
  { id: "tasks", label: "任务", icon: Bell },
  { id: "friends", label: "好友", icon: Settings },
  { id: "me", label: "我的", icon: Crown },
];

export function HomePage() {
  const navigate = useNavigate();
  const [user, setUser] = useState<DemoUser | null>(null);

  useEffect(() => {
    const currentUser = getCurrentUser();
    if (!currentUser) {
      navigate("/login", { replace: true });
      return;
    }
    setUser(currentUser);
  }, [navigate]);

  async function handleLogout() {
    try {
      await logoutOAuthSession();
    } catch {
      // Local logout should still work if the backend is unavailable.
    }
    logout();
    navigate("/login", { replace: true });
  }

  function enterArea(area: "knowledge-castle" | "knowledge-square" | "friend-castle" | "circle-garden") {
    if (area === "knowledge-square") {
      navigate("/stories");
      return;
    }
    navigate(`/chat?scene=${area}`);
  }

  if (!user) {
    return null;
  }

  return (
    <main className="home-page">
      <header className="home-topbar">
        <div className="profile-chip">
          <span className="avatar">吟</span>
          <span>{user.name}</span>
        </div>
        <h1>吟游诗人</h1>
        <div className="top-actions">
          <button type="button" aria-label="通知">
            <Bell />
          </button>
          <button type="button" aria-label="邮件">
            <Mail />
          </button>
          <button type="button" aria-label="退出登录" onClick={handleLogout}>
            <LogOut />
          </button>
        </div>
      </header>

      <section className="map-stage">
        <img src={mapImage} alt="知识地图" />
        <button className="map-hotspot castle" type="button" onClick={() => enterArea("knowledge-castle")}>
          我的知识城堡
        </button>
        <button className="map-hotspot square" type="button" onClick={() => enterArea("knowledge-square")}>
          知识广场
        </button>
        <button className="map-hotspot friends" type="button" onClick={() => enterArea("friend-castle")}>
          好友城堡
        </button>
        <button className="map-hotspot garden" type="button" onClick={() => enterArea("circle-garden")}>
          圈子花园
        </button>
      </section>

      <nav className="home-bottom-nav" aria-label="主导航">
        {navItems.map((item, index) => {
          const Icon = item.icon;
          return (
            <button key={item.id} className={index === 0 ? "active" : ""} type="button">
              <Icon />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </main>
  );
}
