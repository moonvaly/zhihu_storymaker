import { ArrowLeft, Loader2, RotateCcw, Send } from "lucide-react";
import axios from "axios";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import chatLogo from "../assets/kanshan/kanshan.png";
import {
  ChatMessage,
  ChatScene,
  interactStoryGame,
  isChatScene,
  restartStoryGame,
  sceneCopy,
  sendChatMessage,
  startStoryGame,
  StoryChoice,
} from "../services/chat";

function apiErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError<{ error?: string }>(error)) {
    return error.response?.data?.error || fallback;
  }
  return fallback;
}

export function ChatPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const sceneParam = searchParams.get("scene");
  const workId = searchParams.get("work_id");
  const scene: ChatScene = isChatScene(sceneParam) ? sceneParam : "knowledge-castle";
  const copy = sceneCopy[scene];
  const isStoryScene = scene === "knowledge-square";

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [choices, setChoices] = useState<StoryChoice[]>([]);
  const [gameId, setGameId] = useState("");
  const [input, setInput] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const initialMessage = useMemo<ChatMessage>(
    () => ({
      role: "assistant",
      content: copy.intro,
    }),
    [copy.intro],
  );

  useEffect(() => {
    if (!isStoryScene) {
      setMessages([initialMessage]);
      return;
    }

    if (!workId) {
      setError("缺少故事 ID，请回到知识广场选择故事。");
      setMessages([initialMessage]);
      return;
    }

    let active = true;
    setIsLoading(true);
    setError("");

    async function bootStory() {
      try {
        const result = await startStoryGame(workId as string);
        if (!active) {
          return;
        }
        setGameId(result.game_id);
        setMessages(result.messages.length ? result.messages : [initialMessage]);
        setChoices(result.choices || []);
      } catch (caught) {
        if (active) {
          setError(apiErrorMessage(caught, "故事游戏暂时无法启动，请稍后再试。"));
          setMessages([initialMessage]);
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void bootStory();

    return () => {
      active = false;
    };
  }, [initialMessage, isStoryScene, workId]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isStoryScene) {
      return;
    }
    const text = input.trim();
    if (!text || isLoading) {
      return;
    }

    setInput("");
    setError("");
    setMessages((current) => [...current, { role: "user", content: text }]);
    setIsLoading(true);

    try {
      if (isStoryScene) {
        if (!gameId) {
          setError("故事还没有准备好，请稍后再试。");
          return;
        }
        const result = await interactStoryGame(gameId, { input: text });
        setChoices(result.choices || []);
        setMessages((current) => [...current, ...result.messages]);
      } else {
        const result = await sendChatMessage(scene, text);
        setMessages((current) => [...current, { role: "assistant", content: result.reply }]);
      }
    } catch (caught) {
      setError(
        apiErrorMessage(caught, isStoryScene ? "故事交互失败，请稍后再试。" : "消息发送失败，请稍后再试。"),
      );
    } finally {
      setIsLoading(false);
    }
  }

  async function handleChoice(choice: StoryChoice) {
    if (!gameId || isLoading) {
      return;
    }

    setError("");
    setChoices([]);
    setMessages((current) => [...current, { role: "user", content: choice.text }]);
    setIsLoading(true);

    try {
      const result = await interactStoryGame(gameId, { choice_id: choice.choice_id });
      setChoices(result.choices || []);
      setMessages((current) => [...current, ...result.messages]);
    } catch (caught) {
      setError(apiErrorMessage(caught, "选项交互失败，请稍后再试。"));
    } finally {
      setIsLoading(false);
    }
  }

  async function handleRestart() {
    if (!isStoryScene || !gameId || !workId || isLoading) {
      return;
    }

    setError("");
    setChoices([]);
    setIsLoading(true);

    try {
      const result = await restartStoryGame(gameId, workId);
      setGameId(result.game_id);
      setMessages(result.messages.length ? result.messages : [initialMessage]);
      setChoices(result.choices || []);
    } catch (caught) {
      setError(apiErrorMessage(caught, "故事重新开始失败，请稍后再试。"));
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="chat-page">
      <header className="subpage-topbar">
        <button type="button" onClick={() => navigate(isStoryScene ? "/stories" : "/")} aria-label="返回">
          <ArrowLeft />
        </button>
        <h1>{copy.title}</h1>
        {isStoryScene ? (
          <button type="button" onClick={handleRestart} disabled={!gameId || isLoading} aria-label="重新开始">
            <RotateCcw />
          </button>
        ) : (
          <span />
        )}
      </header>

      <section className="chat-layout">
        <aside className="chat-character">
          <img src={chatLogo} alt="吟游诗人" />
          <p>与吟游诗人对话</p>
          <div className="chat-author">
            <span>吟游诗人：阿杜紫檀</span>
            <div>
              <a href="https://www.zhihu.com/people/du-chang-an-33" target="_blank" rel="noreferrer">
                知乎主页
              </a>
              <a href="https://github.com/moonvaly/zhihu_storymaker" target="_blank" rel="noreferrer">
                GitHub
              </a>
            </div>
          </div>
          <div className="chat-examples">
            <span>可以这样问</span>
            <ul>
              {copy.examples.map((example) => (
                <li key={example}>{example}</li>
              ))}
            </ul>
          </div>
        </aside>

        <section className="chat-panel">
          <div className="chat-messages">
            {messages.map((message, index) => (
              <div key={`${message.role}-${index}`} className={`chat-bubble ${message.role}`}>
                {message.content}
              </div>
            ))}
            {isLoading ? (
              <div className="chat-bubble assistant loading-bubble">
                <Loader2 className="spin-icon" />
                正在思考...
              </div>
            ) : null}
          </div>

          {choices.length ? (
            <div className="story-choice-list">
              {choices.map((choice) => (
                <button key={choice.choice_id} type="button" onClick={() => handleChoice(choice)}>
                  {choice.text}
                </button>
              ))}
            </div>
          ) : null}

          {error ? <p className="form-error">{error}</p> : null}

          <form className="chat-input-bar" onSubmit={handleSubmit}>
            <input
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder={copy.placeholder}
              disabled={isStoryScene}
            />
            <button type="submit" disabled={isStoryScene || isLoading || !input.trim()} aria-label="发送">
              <Send />
            </button>
          </form>
        </section>
      </section>
    </main>
  );
}
