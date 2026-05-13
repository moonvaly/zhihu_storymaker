import { ArrowLeft, BookOpen, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchStories, StorySummary } from "../services/chat";

export function StoriesPage() {
  const navigate = useNavigate();
  const [stories, setStories] = useState<StorySummary[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadStories() {
      try {
        const items = await fetchStories();
        if (active) {
          setStories(items);
        }
      } catch {
        if (active) {
          setError("故事列表暂时无法加载，请稍后再试。");
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void loadStories();

    return () => {
      active = false;
    };
  }, []);

  return (
    <main className="stories-page">
      <header className="subpage-topbar">
        <button type="button" onClick={() => navigate("/")} aria-label="返回首页">
          <ArrowLeft />
        </button>
        <h1>知识广场</h1>
        <span />
      </header>

      <section className="stories-hero">
        <BookOpen aria-hidden="true" />
        <div>
          <h2>选择一个故事，开始互动冒险</h2>
          <p>吟游诗人会把知乎盐言故事改编成分支式文字游戏。</p>
        </div>
      </section>

      {isLoading ? (
        <div className="stories-state">
          <Loader2 className="spin-icon" />
          <span>正在读取故事列表...</span>
        </div>
      ) : error ? (
        <div className="stories-state error-state">{error}</div>
      ) : (
        <section className="stories-grid">
          {stories.map((story) => (
            <article key={story.work_id} className="story-card">
              {story.artwork ? <img src={story.artwork} alt="" /> : <div className="story-cover-fallback" />}
              <div className="story-card-body">
                <h3>{story.title}</h3>
                {story.author_name ? (
                  <div className="story-author">
                    {story.author_avatar ? <img src={story.author_avatar} alt="" /> : null}
                    <span>原作者：{story.author_name}</span>
                  </div>
                ) : null}
                <p>{story.description || "这是一段等待你进入的故事。"}</p>
                {story.author_name ? (
                  <p className="story-attribution">
                    改编自知乎盐言故事《{story.title}》，作者：{story.author_name}
                  </p>
                ) : null}
                <div className="story-tags">
                  {(story.labels || []).slice(0, 3).map((label) => (
                    <span key={label}>{label}</span>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => navigate(`/chat?scene=knowledge-square&work_id=${story.work_id}`)}
                >
                  创建或进入游戏
                </button>
              </div>
            </article>
          ))}
        </section>
      )}
    </main>
  );
}
