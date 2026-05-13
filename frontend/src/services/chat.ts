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
  author_name?: string;
  author_avatar?: string;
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

export const sceneCopy: Record<ChatScene, { title: string; intro: string; placeholder: string; examples: string[] }> = {
  "knowledge-castle": {
    title: "我的知识城堡",
    intro: "欢迎回到你的知识城堡。你可以整理灵感、检索资料，或让我帮你总结一段内容。",
    placeholder: "输入你想整理的知识、问题或想法...",
    examples: ["看看知乎热榜前 10 条", "在知乎搜索 AI Agent", "直答：怎么做一个交互式故事游戏"],
  },
  "knowledge-square": {
    title: "交互故事",
    intro: "选择故事后，吟游诗人会把它改编成可交互的文字冒险。",
    placeholder: "请选择下方选项推进剧情...",
    examples: ["点击下方选项推进剧情", "每个选择会进入已生成的分支", "故事未生成时会提示返回选择其他故事"],
  },
  "friend-castle": {
    title: "好友城堡",
    intro: "这里是好友城堡。你可以查看粉丝，也可以直接使用搜索、直答和热榜能力。",
    placeholder: "输入你想聊的话题...",
    examples: ["在知乎搜索 AI Agent", "直答：如何让互动更自然", "查看我的粉丝列表"],
  },
  "circle-garden": {
    title: "圈子花园",
    intro: "圈子花园适合沉淀讨论。你可以查询指定圈子动态，也可以使用搜索、直答和发布想法。",
    placeholder: "输入你想讨论的观点...",
    examples: ["查询黑客松脑洞补给站", "发布一条想法：今天的灵感是...", "知乎搜索圈子运营"],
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

export async function restartStoryGame(gameId: string, workId: string): Promise<StoryStartResponse> {
  const response = await axios.post<StoryStartResponse>(
    buildBackendUrl("/api/chat/story/restart"),
    { game_id: gameId, work_id: workId },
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
