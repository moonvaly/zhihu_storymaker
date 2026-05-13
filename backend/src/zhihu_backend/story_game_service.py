from __future__ import annotations

import json
import os
import random
import re
import hashlib
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .chat_gateway import ChatGatewayError, get_story_detail
from .config import Settings
from .intent_agent import IntentLLMClient


@dataclass
class StoryData:
    work_id: str
    title: str
    author_name: str
    author_avatar: str
    introduction: str
    content: str
    labels: list[str]


class StoryStorage:
    def __init__(self, data_dir: Path):
        self._games = data_dir / "games"
        self._scenes = data_dir / "scenes"
        self._states = data_dir / "states"
        self._conversations = data_dir / "conversations"
        self._user_records = data_dir / "user_records"
        for directory in [self._games, self._scenes, self._states, self._conversations, self._user_records]:
            directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _uid() -> str:
        return uuid.uuid4().hex[:8]

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _read(path: Path) -> dict[str, Any] | list[dict[str, Any]] | None:
        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError:
            return None
        except json.JSONDecodeError as exc:
            raise ChatGatewayError(f"Invalid story game storage: {path.name}", status_code=500) from exc

    @staticmethod
    def _write(path: Path, data: dict[str, Any] | list[dict[str, Any]]) -> None:
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        os.replace(tmp, path)

    @staticmethod
    def _path(directory: Path, game_id: str) -> Path:
        return directory / f"{game_id}.json"

    def save_game(self, game: dict[str, Any]) -> None:
        game.setdefault("created_at", self._now())
        game["updated_at"] = self._now()
        self._write(self._path(self._games, game["game_id"]), game)

    def load_game(self, game_id: str) -> dict[str, Any] | None:
        data = self._read(self._path(self._games, game_id))
        return data if isinstance(data, dict) else None

    def find_game_by_work_id(self, work_id: str) -> dict[str, Any] | None:
        for path in sorted(self._games.glob("*.json")):
            data = self._read(path)
            if isinstance(data, dict) and str(data.get("work_id", "")) == str(work_id):
                return data
        return None

    def save_scenes(self, game_id: str, scenes: list[dict[str, Any]]) -> None:
        self._write(self._path(self._scenes, game_id), scenes)

    def load_scenes(self, game_id: str) -> list[dict[str, Any]]:
        data = self._read(self._path(self._scenes, game_id))
        return data if isinstance(data, list) else []

    def append_scene(self, game_id: str, scene: dict[str, Any]) -> None:
        scenes = self.load_scenes(game_id)
        scenes.append(scene)
        self.save_scenes(game_id, scenes)

    def load_scene(self, game_id: str, scene_id: str) -> dict[str, Any] | None:
        for scene in self.load_scenes(game_id):
            if scene.get("scene_id") == scene_id:
                return scene
        return None

    def load_random_ending_scene(self, game_id: str) -> dict[str, Any] | None:
        scenes = self.load_scenes(game_id)
        endings = [scene for scene in scenes if scene.get("is_ending")]
        if not endings:
            endings = [scene for scene in scenes if not scene.get("choices")]
        return random.choice(endings) if endings else None

    def save_state(self, game_id: str, state: dict[str, Any]) -> None:
        state["updated_at"] = self._now()
        self._write(self._path(self._states, game_id), state)

    def load_state(self, game_id: str) -> dict[str, Any] | None:
        data = self._read(self._path(self._states, game_id))
        return data if isinstance(data, dict) else None

    def append_message(self, game_id: str, message: dict[str, Any]) -> None:
        message.setdefault("id", self._uid())
        message.setdefault("timestamp", self._now())
        messages = self.load_conversation(game_id)
        messages.append(message)
        self._write(self._path(self._conversations, game_id), messages)

    def load_conversation(self, game_id: str) -> list[dict[str, Any]]:
        data = self._read(self._path(self._conversations, game_id))
        return data if isinstance(data, list) else []

    def save_conversation(self, game_id: str, messages: list[dict[str, Any]]) -> None:
        self._write(self._path(self._conversations, game_id), messages)

    @staticmethod
    def _user_dir_name(user_key: str) -> str:
        return hashlib.sha256(user_key.encode("utf-8")).hexdigest()[:24]

    def _user_directory(self, user_key: str) -> Path:
        directory = self._user_records / self._user_dir_name(user_key)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def _user_state_path(self, user_key: str, game_id: str) -> Path:
        directory = self._user_directory(user_key) / "states"
        directory.mkdir(parents=True, exist_ok=True)
        return self._path(directory, game_id)

    def _user_conversation_path(self, user_key: str, game_id: str) -> Path:
        directory = self._user_directory(user_key) / "conversations"
        directory.mkdir(parents=True, exist_ok=True)
        return self._path(directory, game_id)

    def save_user_state(self, user_key: str, game_id: str, state: dict[str, Any]) -> None:
        state["updated_at"] = self._now()
        self._write(self._user_state_path(user_key, game_id), state)

    def load_user_state(self, user_key: str, game_id: str) -> dict[str, Any] | None:
        data = self._read(self._user_state_path(user_key, game_id))
        return data if isinstance(data, dict) else None

    def save_user_conversation(self, user_key: str, game_id: str, messages: list[dict[str, Any]]) -> None:
        self._write(self._user_conversation_path(user_key, game_id), messages)

    def load_user_conversation(self, user_key: str, game_id: str) -> list[dict[str, Any]]:
        data = self._read(self._user_conversation_path(user_key, game_id))
        return data if isinstance(data, list) else []

    def append_user_message(self, user_key: str, game_id: str, message: dict[str, Any]) -> None:
        message.setdefault("id", self._uid())
        message.setdefault("timestamp", self._now())
        messages = self.load_user_conversation(user_key, game_id)
        messages.append(message)
        self.save_user_conversation(user_key, game_id, messages)


class StoryGameService:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._storage = StoryStorage(Path(settings.story_game_data_dir))

    def create_game(self, work_id: str) -> dict[str, Any]:
        try:
            numeric_work_id = int(work_id)
        except (TypeError, ValueError) as exc:
            raise ChatGatewayError("work_id must be an integer", status_code=400) from exc

        story = self._fetch_story(numeric_work_id)
        game_id = self._storage._uid()
        llm_result = self._call_llm(
            self._make_create_system_prompt(story, game_id),
            f"故事标题：{story.title}\n故事导语：{story.introduction}\n\n故事正文：\n{story.content}",
        )

        scenes = llm_result.get("scenes", [])
        if not scenes:
            raise ChatGatewayError("Story game LLM did not return scenes", status_code=502)

        attribution = llm_result.get(
            "attribution",
            f"改编自知乎盐言故事《{story.title}》，作者：{story.author_name}",
        )
        initial_scene_id = scenes[0]["scene_id"]
        game_meta = {
            "game_id": game_id,
            "work_id": str(numeric_work_id),
            "title": story.title,
            "author_name": story.author_name,
            "author_avatar": story.author_avatar,
            "chapter_name": story.title,
            "introduction": story.introduction,
            "labels": story.labels,
            "attribution": attribution,
            "initial_scene_id": initial_scene_id,
        }
        self._storage.save_game(game_meta)
        self._storage.save_scenes(game_id, scenes)
        self._storage.save_state(
            game_id,
            {
                "game_id": game_id,
                "current_scene_id": initial_scene_id,
                "player_name": "",
                "history_scenes": [initial_scene_id],
                "flags": llm_result.get("initial_flags", {}),
            },
        )
        self._storage.append_message(
            game_id,
            {
                "scene_id": initial_scene_id,
                "role": "system",
                "content": scenes[0]["content"],
                "metadata": {},
            },
        )
        return {"game_id": game_id, "attribution": attribution, "initial_scene": scenes[0]}

    def get_game(self, game_id: str) -> dict[str, Any]:
        meta = self._storage.load_game(game_id)
        if not meta:
            raise ChatGatewayError("Game not found", status_code=404)
        state = self._storage.load_state(game_id)
        current_scene = None
        if state:
            current_scene = self._storage.load_scene(game_id, state["current_scene_id"])
        return {
            "game_id": game_id,
            "metadata": meta,
            "attribution": meta.get("attribution", ""),
            "current_scene": current_scene,
            "state": state,
        }

    def get_conversations(self, game_id: str) -> dict[str, Any]:
        self.get_game(game_id)
        return {"game_id": game_id, "messages": self._storage.load_conversation(game_id)}

    def find_game_by_work_id(self, work_id: str) -> dict[str, Any]:
        meta = self._storage.find_game_by_work_id(work_id)
        if not meta:
            raise ChatGatewayError("Story game has not been generated", status_code=404)
        return self.get_game(str(meta["game_id"]))

    def start_user_game(self, work_id: str, user_key: str) -> dict[str, Any]:
        meta = self._storage.find_game_by_work_id(work_id)
        if not meta:
            raise ChatGatewayError("Story game has not been generated", status_code=404)
        game_id = str(meta["game_id"])
        if not self._storage.load_user_state(user_key, game_id):
            self.reset_user_game(game_id, user_key)
        return self.get_user_game(game_id, user_key)

    def reset_user_game(self, game_id: str, user_key: str) -> dict[str, Any]:
        meta = self._storage.load_game(game_id)
        if not meta:
            raise ChatGatewayError("Game not found", status_code=404)
        initial_scene_id = str(meta.get("initial_scene_id") or "")
        initial_scene = self._storage.load_scene(game_id, initial_scene_id)
        if not initial_scene:
            raise ChatGatewayError("Initial story scene has not been generated", status_code=404)
        self._storage.save_user_state(
            user_key,
            game_id,
            {
                "game_id": game_id,
                "user_key": user_key,
                "current_scene_id": initial_scene_id,
                "player_name": "",
                "history_scenes": [initial_scene_id],
                "flags": {},
            },
        )
        self._storage.save_user_conversation(
            user_key,
            game_id,
            [
                {
                    "scene_id": initial_scene_id,
                    "role": "system",
                    "content": initial_scene.get("content", ""),
                    "metadata": {"restart": True},
                    "timestamp": self._storage._now(),
                }
            ],
        )
        return self.get_user_game(game_id, user_key)

    def get_user_game(self, game_id: str, user_key: str) -> dict[str, Any]:
        meta = self._storage.load_game(game_id)
        if not meta:
            raise ChatGatewayError("Game not found", status_code=404)
        state = self._storage.load_user_state(user_key, game_id)
        if not state:
            return self.reset_user_game(game_id, user_key)
        current_scene = self._storage.load_scene(game_id, state["current_scene_id"])
        if not current_scene:
            raise ChatGatewayError("Story scene has not been generated", status_code=404)
        return {
            "game_id": game_id,
            "metadata": meta,
            "attribution": meta.get("attribution", ""),
            "current_scene": current_scene,
            "state": state,
        }

    def get_user_conversations(self, game_id: str, user_key: str) -> dict[str, Any]:
        self.get_user_game(game_id, user_key)
        return {"game_id": game_id, "messages": self._storage.load_user_conversation(user_key, game_id)}

    def interact(
        self,
        game_id: str,
        *,
        user_key: str | None = None,
        user_input: str | None = None,
        choice_id: str | None = None,
    ) -> dict[str, Any]:
        if not user_input and not choice_id:
            raise ChatGatewayError("input or choice_id is required", status_code=400)

        state = self._storage.load_user_state(user_key, game_id) if user_key else self._storage.load_state(game_id)
        game_meta = self._storage.load_game(game_id)
        if not state or not game_meta:
            raise ChatGatewayError("Game not found", status_code=404)

        current_scene = self._storage.load_scene(game_id, state["current_scene_id"])
        if not current_scene:
            return self._recover_user_game(
                game_id,
                user_key,
                "剧情节点已损坏，已回到起点。",
            )
        if choice_id and current_scene:
            for choice in current_scene.get("choices", []):
                if choice.get("choice_id") == choice_id:
                    next_scene_id = choice.get("next_scene_id")
                    next_scene = self._storage.load_scene(game_id, next_scene_id) if next_scene_id else None
                    if not next_scene:
                        next_scene = self._storage.load_random_ending_scene(game_id)
                    if not next_scene:
                        return self._recover_user_game(
                            game_id,
                            user_key,
                            "当前分支已损坏，已回到起点。",
                        )
                    return self._advance_to_scene(game_id, state, next_scene, choice, user_key=user_key)
            raise ChatGatewayError("Invalid story choice", status_code=400)

        raise ChatGatewayError("Please choose an available story option", status_code=400)

    def _fetch_story(self, work_id: int) -> StoryData:
        detail = get_story_detail(self._settings, str(work_id))
        title = detail.get("title") or detail.get("chapter_name") or f"故事 {work_id}"
        return StoryData(
            work_id=str(detail.get("work_id", work_id)),
            title=title,
            author_name=detail.get("author_name", ""),
            author_avatar=detail.get("author_avatar", ""),
            introduction=detail.get("introduction", ""),
            content=detail.get("content", ""),
            labels=detail.get("labels", []),
        )

    def _call_llm(self, system: str, user: str, retry: bool = True) -> dict[str, Any]:
        completion = IntentLLMClient(
            self._settings.llm_api_key,
            self._settings.llm_api_base,
            self._settings.llm_model,
            timeout=60,
        ).chat_completion([{"role": "system", "content": system}, {"role": "user", "content": user}])
        text = ((completion.get("choices") or [{}])[0].get("message") or {}).get("content", "")
        try:
            return _parse_llm_json(text)
        except ChatGatewayError:
            if retry:
                return self._call_llm(
                    system + "\n\nIMPORTANT: Output ONLY valid JSON. No markdown fences, no extra text.",
                    user,
                    retry=False,
                )
            raise

    def _make_create_system_prompt(self, story: StoryData, game_id: str) -> str:
        return f"""你是一个互动故事游戏引擎。根据提供的知乎盐言故事内容，创建一个分支式互动游戏。

规则：
1. 开场必须包含标识：「改编自知乎盐言故事《{story.title}》，作者：{story.author_name}」
2. 将故事改编为第二人称视角的互动叙事
3. 生成开场场景和2-4个初始分支选择
4. 保留故事的核心冲突和角色
5. scene_id 前缀统一使用 {game_id}_scene_
6. 输出严格 JSON，不要包含 markdown 代码块

输出格式：
{{
  "attribution": "改编自知乎盐言故事《xxx》，作者：xxx",
  "initial_flags": {{}},
  "scenes": [
    {{
      "scene_id": "{game_id}_scene_start",
      "content": "开场叙事...",
      "is_ending": false,
      "choices": [
        {{"choice_id": "c1", "text": "选项描述", "next_scene_id": "{game_id}_scene_1"}},
        {{"choice_id": "c2", "text": "选项描述", "next_scene_id": null}}
      ]
    }}
  ]
}}"""

    def _advance_to_scene(
        self,
        game_id: str,
        state: dict[str, Any],
        scene: dict[str, Any],
        choice: dict[str, Any],
        *,
        user_key: str | None = None,
    ) -> dict[str, Any]:
        scene_id = scene["scene_id"]
        state["current_scene_id"] = scene_id
        if scene_id not in state["history_scenes"]:
            state["history_scenes"].append(scene_id)
        user_message = {
            "scene_id": scene_id,
            "role": "user",
            "content": f"[选择] {choice['text']}",
            "metadata": {"choice_id": choice["choice_id"]},
        }
        system_message = {"scene_id": scene_id, "role": "system", "content": scene["content"], "metadata": {}}
        if user_key:
            self._storage.save_user_state(user_key, game_id, state)
            self._storage.append_user_message(user_key, game_id, user_message)
            self._storage.append_user_message(user_key, game_id, system_message)
        else:
            self._storage.save_state(game_id, state)
            self._storage.append_message(game_id, user_message)
            self._storage.append_message(game_id, system_message)
        return {
            "scene_id": scene_id,
            "narrative": scene["content"],
            "choices": scene.get("choices", []),
            "is_ending": scene.get("is_ending", False),
            "flags_updated": {},
        }

    def _recover_user_game(self, game_id: str, user_key: str | None, notice: str) -> dict[str, Any]:
        meta = self._storage.load_game(game_id)
        if not meta:
            raise ChatGatewayError("Game not found", status_code=404)
        initial_scene_id = str(meta.get("initial_scene_id") or "")
        initial_scene = self._storage.load_scene(game_id, initial_scene_id)
        if not initial_scene:
            raise ChatGatewayError("Initial story scene has not been generated", status_code=404)

        recovery_state = {
            "game_id": game_id,
            "current_scene_id": initial_scene_id,
            "player_name": "",
            "history_scenes": [initial_scene_id],
            "flags": {},
        }
        if user_key:
            self._storage.save_user_state(user_key, game_id, recovery_state)
            self._storage.save_user_conversation(
                user_key,
                game_id,
                [
                    {
                        "scene_id": initial_scene_id,
                        "role": "system",
                        "content": initial_scene.get("content", ""),
                        "metadata": {"recovered": True},
                    }
                ],
            )
        else:
            self._storage.save_state(game_id, recovery_state)
            self._storage.save_conversation(
                game_id,
                [
                    {
                        "scene_id": initial_scene_id,
                        "role": "system",
                        "content": initial_scene.get("content", ""),
                        "metadata": {"recovered": True},
                    }
                ],
            )

        return {
            "scene_id": initial_scene_id,
            "narrative": f"{notice}\n\n{initial_scene.get('content', '')}".strip(),
            "choices": initial_scene.get("choices", []),
            "is_ending": bool(initial_scene.get("is_ending", False)),
            "flags_updated": {},
        }

    def _generate_response(
        self,
        game_id: str,
        state: dict[str, Any],
        game_meta: dict[str, Any],
        current_scene: dict[str, Any] | None,
        user_input: str,
    ) -> dict[str, Any]:
        scene_content = current_scene["content"] if current_scene else "(游戏开始)"
        scene_choices = json.dumps(current_scene.get("choices", []), ensure_ascii=False) if current_scene else "[]"
        recent_messages = self._storage.load_conversation(game_id)[-6:]
        recent_text = "\n".join(f"[{item['role']}] {item['content']}" for item in recent_messages)
        system = f"""你是一个互动故事游戏引擎，正在运行知乎盐言故事改编的互动叙事游戏。
根据玩家输入，以第二人称视角生成下一段叙事，并在适当位置提供 2-3 个选择。
输出严格 JSON：
{{
  "narrative": "叙事内容",
  "choices": [{{"choice_id": "cN", "text": "选项描述", "next_scene_id": "{game_id}_scene_N"}}],
  "is_ending": false,
  "flags_update": {{}},
  "new_scene_id": "{game_id}_scene_X"
}}"""
        user = (
            f"故事标题：{game_meta['title']}\n作者：{game_meta['author_name']}\n{game_meta['attribution']}\n\n"
            f"当前场景：\n{scene_content}\n\n当前选项：\n{scene_choices}\n\n"
            f"游戏状态：\n{json.dumps(state.get('flags', {}), ensure_ascii=False)}\n\n"
            f"最近对话：\n{recent_text}\n\n玩家输入：{user_input}"
        )
        llm_result = self._call_llm(system, user)
        narrative = llm_result.get("narrative", "")
        choices = llm_result.get("choices", [])
        flags_update = llm_result.get("flags_update", {})
        existing_scenes = self._storage.load_scenes(game_id)
        scene_counter = len(existing_scenes) + 1
        new_scene_id = f"{game_id}_scene_{scene_counter}"

        for choice in choices:
            if not choice.get("next_scene_id"):
                scene_counter += 1
                choice["next_scene_id"] = f"{game_id}_scene_{scene_counter}"

        new_scene = {
            "scene_id": new_scene_id,
            "game_id": game_id,
            "content": narrative,
            "is_ending": bool(llm_result.get("is_ending", False)),
            "choices": choices,
        }
        self._storage.append_scene(game_id, new_scene)
        state["current_scene_id"] = new_scene_id
        if new_scene_id not in state["history_scenes"]:
            state["history_scenes"].append(new_scene_id)
        state.setdefault("flags", {}).update(flags_update)
        self._storage.save_state(game_id, state)
        self._storage.append_message(game_id, {"scene_id": new_scene_id, "role": "user", "content": user_input})
        self._storage.append_message(
            game_id,
            {
                "scene_id": new_scene_id,
                "role": "system",
                "content": narrative,
                "metadata": {"flags_updated": flags_update, "new_scenes_generated": [new_scene_id]},
            },
        )
        return {
            "scene_id": new_scene_id,
            "narrative": narrative,
            "choices": choices,
            "is_ending": new_scene["is_ending"],
            "flags_updated": flags_update,
        }


def _parse_llm_json(text: str) -> dict[str, Any]:
    match = re.search(r"\{.*\}", text.strip(), flags=re.S)
    if not match:
        raise ChatGatewayError("No JSON object found in story game LLM response", status_code=502)
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ChatGatewayError("Failed to parse story game LLM response", status_code=502) from exc
    if not isinstance(data, dict):
        raise ChatGatewayError("Invalid story game LLM response", status_code=502)
    return data
