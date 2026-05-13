import axios from "axios";
import { buildBackendUrl } from "../config/oauth";

export type ChatScene = "knowledge-castle" | "knowledge-square" | "friend-castle" | "circle-garden";

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type StorySummary = {
  work_id: string;
  title: string;
  artwork?: string;
  tab_artwork?: string;
  description?: string;
  labels?: string[];
};

export type StoryChoice = {
  choice_id: string;
  text: string;
  next_scene_id?: string | null;
};

export type StoryStartResponse = {
  work_id: string;
  game_id: string;
  attribution?: string;
  messages: ChatMessage[];
  choices: StoryChoice[];
};

export type StoryInteractResponse = {
  game_id: string;
  narrative: string;
  messages: ChatMessage[];
  choices: StoryChoice[];
  is_ending: boolean;
};

export const sceneCopy: Record<ChatScene, { title: string; intro: string; placeholder: string }> = {
  "knowledge-castle": {
    title: "我的知识城堡",
    intro: "欢迎回到你的知识城堡。你可以整理灵感、检索资料，或让我帮你总结一段内容。",
    placeholder: "输入你想整理的知识、问题或想法...",
  },
  "knowledge-square": {
    title: "知识广场",
    intro: "选择故事后，吟游诗人会把它改编成可交互的文字冒险。",
    placeholder: "输入你的行动，或点击下方选项...",
  },
  "friend-castle": {
    title: "好友城堡",
    intro: "这里是好友城堡。你可以问我如何发现同好、整理互动话题，或准备分享内容。",
    placeholder: "输入你想聊的话题...",
  },
  "circle-garden": {
    title: "圈子花园",
    intro: "圈子花园适合沉淀讨论。你可以让我帮你构思发帖、整理观点或生成讨论问题。",
    placeholder: "输入你想讨论的观点...",
  },
};

export function isChatScene(value: string | null): value is ChatScene {
  return Boolean(value && value in sceneCopy);
}

export async function fetchStories(): Promise<StorySummary[]> {
  const response = await axios.get<{ stories: StorySummary[] }>(buildBackendUrl("/api/stories"), {
    withCredentials: true,
  });
  return response.data.stories;
}

export async function sendChatMessage(scene: ChatScene, message: string) {
  const response = await axios.post<{ reply: string; suggestions: string[] }>(
    buildBackendUrl("/api/chat/message"),
    { scene, message },
    { withCredentials: true },
  );
  return response.data;
}

export async function startStoryGame(workId: string): Promise<StoryStartResponse> {
  const response = await axios.post<StoryStartResponse>(
    buildBackendUrl("/api/chat/story/start"),
    { work_id: workId },
    { withCredentials: true },
  );
  return response.data;
}

export async function interactStoryGame(
  gameId: string,
  payload: { input?: string; choice_id?: string },
): Promise<StoryInteractResponse> {
  const response = await axios.post<StoryInteractResponse>(
    buildBackendUrl("/api/chat/story/interact"),
    { game_id: gameId, ...payload },
    { withCredentials: true },
  );
  return response.data;
}
