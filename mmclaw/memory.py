import os
import json
import glob
import tempfile
import threading
from datetime import datetime

DEFAULT_SESSION_CONTEXT_TOKENS = 96_000
DEFAULT_SESSION_COMPACTION_RATIO = 0.5
MAX_MESSAGE_TEXT_TOKENS = 16_000
MESSAGE_TRUNCATION_MARKER = "\n\n[Message shortened. Some text was omitted.]\n\n"
MAX_MEMORY_ENTRY_CHARS = 500
MAX_TOTAL_MEMORY_CHARS = 10000
MAX_SESSION_SUMMARY_CHARS = 4_000
SESSION_SUMMARY_INPUT_CHARS = 24_000




def _character_units(char):
    return 4 if "\u4e00" <= char <= "\u9fff" else 1


def _text_units(text):
    chinese = sum(1 for char in text if "\u4e00" <= char <= "\u9fff")
    return len(text) + 3 * chinese


def _estimate_tokens(text):
    if not isinstance(text, str):
        text = json.dumps(text, ensure_ascii=False)
    return _text_units(text) // 4


def _fitting_characters(characters, units):
    count = 0
    for char in characters:
        units -= _character_units(char)
        if units < 0:
            break
        count += 1
    return count


def _truncate_text(text, units):
    if len(text) * 4 <= units or (len(text) <= units and _text_units(text) <= units):
        return text
    marker = MESSAGE_TRUNCATION_MARKER
    remaining = units - _text_units(marker)
    if remaining <= 0:
        return marker[:units]
    head_units = remaining // 2
    head_count = _fitting_characters(text, head_units)
    tail_count = _fitting_characters(reversed(text), remaining - head_units)
    return text[:head_count] + marker + text[len(text) - tail_count:]


def limit_message_text(message):
    """Cap message text without changing image blocks or tool-call metadata."""
    content = message.get("content")
    units = MAX_MESSAGE_TEXT_TOKENS * 4
    if isinstance(content, str):
        limited = _truncate_text(content, units)
        if limited is content:
            return message
        updated = {**message, "content": limited}
        response = message.get("response")
        if isinstance(response, dict) and response.get("result") == content:
            updated["response"] = {**response, "result": limited}
        return updated
    if not isinstance(content, list):
        return message

    parts = []
    changed = False
    for part in content:
        if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str):
            text = part["text"]
            limited = _truncate_text(text, units)
            units -= _text_units(limited)
            if limited is not text:
                changed = True
                part = {**part, "text": limited}
        parts.append(part)
    return {**message, "content": parts} if changed else message


def _message_tokens(message):
    content = message.get("content")
    image_count = 0
    if isinstance(content, list):
        image_count = sum(isinstance(part, dict) and part.get("type") == "image_url" for part in content)
        if image_count:
            content = [
                part for part in content
                if not isinstance(part, dict) or part.get("type") != "image_url"
            ]
    fields = {**message, "content": content}
    if message.get("response") == {"result": message.get("content")}:
        fields.pop("response")
    return _estimate_tokens(fields) + 1_024 * image_count


def request_tokens(messages, tools=None):
    return sum(_message_tokens(message) for message in messages) + (_estimate_tokens(tools) if tools else 0)


class BaseMemory:
    """Kernel-level abstract base. Defines the session memory interface."""
    def __init__(self, system_prompt):
        self.system_prompt = system_prompt
        self.history = [{"role": "system", "content": system_prompt}]

    def add(self, role, content):
        pass

    def add_message(self, message):
        self.add(message.get("role", "user"), message.get("content", ""))

    def get_all(self):
        pass

    def reset(self):
        pass

    def update_system_prompt(self, prompt):
        self.system_prompt = prompt
        if self.history and self.history[0]["role"] == "system":
            self.history[0]["content"] = prompt


class GlobalFileMemory(BaseMemory):
    """Adds cross-session global memory backed by a shared file."""
    GLOBAL_MEMORY_FILE = None

    def global_memory_add(self, text: str) -> str:
        if len(text) > MAX_MEMORY_ENTRY_CHARS:
            return f"Error: memory too long ({len(text)} chars, max {MAX_MEMORY_ENTRY_CHARS}). Please shorten it."
        memories = self._load_global_memories()
        total = sum(len(m["memory"]) for m in memories) + len(text)
        if total > MAX_TOTAL_MEMORY_CHARS:
            return f"Error: total memory full ({total} chars would exceed {MAX_TOTAL_MEMORY_CHARS}). Ask the user to delete some entries first (use memory_list to show them)."
        os.makedirs(os.path.dirname(self.GLOBAL_MEMORY_FILE), exist_ok=True)
        entry = {"date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "memory": text}
        with open(self.GLOBAL_MEMORY_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return "Memory saved."

    def global_memory_list(self) -> str:
        memories = self._load_global_memories()
        if not memories:
            return "No global memories."
        lines = [f"[{i}] ({m['date']}) {m['memory']}" for i, m in enumerate(memories)]
        return "\n".join(lines)

    def global_memory_delete(self, indices) -> str:
        if isinstance(indices, int):
            indices = [indices]
        memories = self._load_global_memories()
        invalid = [i for i in indices if i < 0 or i >= len(memories)]
        if invalid:
            return f"Error: indices {invalid} out of range (0-{len(memories)-1})."
        for i in sorted(set(indices), reverse=True):
            memories.pop(i)
        with open(self.GLOBAL_MEMORY_FILE, "w", encoding="utf-8") as f:
            for m in memories:
                f.write(json.dumps(m, ensure_ascii=False) + "\n")
        remaining = "\n".join(f"[{i}] ({m['date']}) {m['memory']}" for i, m in enumerate(memories))
        return f"Deleted {len(indices)} memor{'y' if len(indices)==1 else 'ies'}. Remaining:\n{remaining or '(none)'}"

    def _load_global_memories(self):
        if not os.path.exists(self.GLOBAL_MEMORY_FILE):
            return []
        memories = []
        try:
            with open(self.GLOBAL_MEMORY_FILE, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            memories.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
        except Exception:
            pass
        return memories

    def _get_history_note(self, dropped):
        return ""

    def _context_history(self):
        return "", self.history[1:]

    def get_all(self):
        summary, messages = self._context_history()

        global_memories = self._load_global_memories()
        if global_memories:
            mem_lines = "\n".join(f"[{m['date']}] {m['memory']}" for m in global_memories)
            global_note = f"\n\n## Global Memory\n{mem_lines}"
        else:
            global_note = ""

        if summary:
            global_note += (
                "\n\n## Earlier Session Summary\n"
                "Use this as historical context. Consult the session log for exact details.\n"
                + summary
            )

        omitted = len(self.history) - 1 - len(messages)
        system = {
            "role": "system",
            "content": self.history[0]["content"] + global_note + self._get_history_note(omitted),
        }
        return [system] + messages


class StatelessMemory(GlobalFileMemory):
    """In-memory session only. No session files, no disk I/O. Used for stateless arg mode (-p).
    Global memory is disabled by default; pass use_global_memory=True to enable it."""
    def __init__(self, system_prompt, use_global_memory=False):
        super().__init__(system_prompt)
        self._use_global_memory = use_global_memory
        if use_global_memory:
            print(f"[*] Global memory: {self.GLOBAL_MEMORY_FILE}")
        else:
            print("[*] Global memory: disabled (use --global-memory to enable)")

    def _load_global_memories(self):
        if not self._use_global_memory:
            return []
        return super()._load_global_memories()

    def global_memory_add(self, text):
        if not self._use_global_memory:
            return "Global memory is disabled in stateless mode. Use --global-memory to enable it."
        return super().global_memory_add(text)

    def global_memory_list(self):
        if not self._use_global_memory:
            return "Global memory is disabled in stateless mode. Use --global-memory to enable it."
        return super().global_memory_list()

    def global_memory_delete(self, indices):
        if not self._use_global_memory:
            return "Global memory is disabled in stateless mode. Use --global-memory to enable it."
        return super().global_memory_delete(indices)

    def add(self, role, content):
        self.history.append({"role": role, "content": content})

    def add_message(self, message):
        self.history.append(message)

    def save_file(self, filename: str, data: bytes) -> str:
        import tempfile
        path = os.path.join(tempfile.gettempdir(), filename)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def reset(self):
        self.history = [{"role": "system", "content": self.system_prompt}]


class FileMemory(GlobalFileMemory):
    SESSIONS_DIR = None

    def __init__(self, system_prompt):
        self._session_lock = threading.Lock()
        self._summary = ""
        self._summarized_until = 1
        os.makedirs(self.SESSIONS_DIR, exist_ok=True)
        latest_dir = self._find_latest_dir()
        if latest_dir:
            try:
                self._load(latest_dir, system_prompt)
                print(f"[*] Resumed session: {os.path.basename(latest_dir)}")
            except Exception as e:
                print(f"[!] Failed to load session {os.path.basename(latest_dir)}: {e}")
                self._start_new(system_prompt)
                print(f"[*] Using new session: {os.path.basename(self.session_dir)}")
        else:
            self._start_new(system_prompt)
            print(f"[*] New session: {os.path.basename(self.session_dir)}")
        print(f"[*] Global memory: {self.GLOBAL_MEMORY_FILE}")

    def _start_new(self, system_prompt):
        super().__init__(system_prompt)
        self._summary = ""
        self._summarized_until = 1
        self.session_dir = self._new_dir()
        os.makedirs(self.session_dir, exist_ok=True)
        os.makedirs(os.path.join(self.session_dir, "files"), exist_ok=True)
        self.session_file = os.path.join(self.session_dir, "messages.jsonl")
        self._append({"role": "system", "content": system_prompt})

    def _new_dir(self):
        now = datetime.now()
        ts = now.strftime("%Y-%m-%d_%H-%M-%S")
        ms = now.microsecond // 1000
        return os.path.join(self.SESSIONS_DIR, f"session_{ts}-{ms:03d}")

    def _find_latest_dir(self):
        dirs = [d for d in glob.glob(os.path.join(self.SESSIONS_DIR, "session_*")) if os.path.isdir(d)]
        return max(dirs, key=os.path.basename) if dirs else None

    def _load(self, session_dir, system_prompt):
        self.session_dir = session_dir
        self.session_file = os.path.join(session_dir, "messages.jsonl")
        self.system_prompt = system_prompt
        self.history = []
        with open(self.session_file, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    self.history.append(json.loads(line))
        if self.history and self.history[0]["role"] == "system":
            self.history[0]["content"] = system_prompt
        self._load_summary()

    def _load_summary(self):
        try:
            with open(os.path.join(self.session_dir, "summary.json"), encoding="utf-8") as f:
                record = json.load(f)
            end = record["summarized_until"]
            summary = record["summary"]
            if type(end) is int and 1 < end <= len(self.history) and isinstance(summary, str) and summary.strip():
                self._summary = summary[:MAX_SESSION_SUMMARY_CHARS]
                self._summarized_until = end
        except (OSError, ValueError, TypeError, KeyError):
            pass

    def _context_history(self):
        return self._summary, self.history[self._summarized_until:]

    def context_status(self, budget, threshold, tools):
        with self._session_lock:
            messages = self.get_all()
            system_tokens = request_tokens(messages[:1])
            history_tokens = request_tokens(messages[1:])
            tool_tokens = _estimate_tokens(tools) if tools else 0
            size = system_tokens + history_tokens + tool_tokens
            trigger = (
                f"{size:,} / {threshold:,} estimated tokens"
                if threshold > 0 else "disabled"
            )
            return (
                "Session context\n"
                f"Request: ~{size:,} / {budget:,} tokens\n"
                f"System: ~{system_tokens:,} • History: ~{history_tokens:,} • Tools: ~{tool_tokens:,} tokens\n"
                f"Messages in context: {len(messages) - 1:,} / {len(self.history) - 1:,} logged\n"
                f"Messages covered by summary: {self._summarized_until - 1:,}\n"
                f"Compaction trigger: {trigger}\n"
                "Estimates include tool definitions. Provider token counts can differ."
            )

    def begin_turn(self, content):
        with self._session_lock:
            turn = self.session_dir, len(self.history)
            self.add("user", content)
            return turn

    def compaction_input(self, session_dir, active_turn_start):
        """Build a bounded summary request covering only earlier turns."""
        with self._session_lock:
            if self.session_dir != session_dir:
                return None
            old = self.history[self._summarized_until:active_turn_start]
            if not old:
                return None
            lines = []
            chars = 0
            end = active_turn_start
            for index, message in enumerate(old, self._summarized_until):
                if (chars >= SESSION_SUMMARY_INPUT_CHARS and message["role"] == "user"
                        and not str(message.get("content", "")).startswith("Tool Output (")):
                    end = index
                    break
                content = message.get("content")
                if isinstance(content, list):
                    content = " ".join(
                        part.get("text", "") for part in content
                        if isinstance(part, dict) and part.get("type") == "text"
                    ) or "[Multimodal content is available in the session log.]"
                if message.get("tool_calls"):
                    content = f"{content or ''}\nTool calls: {json.dumps(message['tool_calls'], ensure_ascii=False)[:500]}"
                content = str(content or "")
                if len(content) > 2_000:
                    content = content[:2_000] + " [Saved message in session log.]"
                line = f"{message['role']}: {content}"
                if chars < SESSION_SUMMARY_INPUT_CHARS:
                    lines.append(line)
                    chars += len(line)
            if chars >= SESSION_SUMMARY_INPUT_CHARS:
                lines.append("[Transcript excerpt limited. The original messages are in the session log.]")
            return self.session_dir, end, self._summary, "\n\n".join(lines)

    def commit_summary(self, session_dir, end, summary):
        with self._session_lock:
            if self.session_dir != session_dir or not self._summarized_until < end <= len(self.history):
                return False
            summary = summary[:MAX_SESSION_SUMMARY_CHARS]
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=session_dir, delete=False) as f:
                    temp_path = f.name
                    json.dump({"summarized_until": end, "summary": summary}, f, ensure_ascii=False)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temp_path, os.path.join(session_dir, "summary.json"))
            finally:
                if temp_path and os.path.exists(temp_path):
                    os.unlink(temp_path)
            self._summary = summary
            self._summarized_until = end
            return True

    def _append(self, entry):
        with open(self.session_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def add(self, role, content):
        self.add_message({"role": role, "content": content})

    def add_message(self, message):
        entry = limit_message_text(message)
        self._append(entry)
        self.history.append(entry)

    @property
    def files_dir(self):
        return os.path.join(self.session_dir, "files")

    def compact_tool_outputs(self, messages):
        """Shorten oversized tool results in the request while retaining the original log."""
        compacted = []
        for message in messages:
            content = message.get("content")
            is_tool_result = message.get("role") == "tool" or (
                message.get("role") == "user" and isinstance(content, str)
                and content.startswith("Tool Output (")
            )
            if is_tool_result and isinstance(content, str) and len(content) > 2_000:
                preview = content[:2_000] + f"\n[Tool output shortened. Saved result in {self.session_file}.]"
                message = {**message, "content": preview}
                if "response" in message:
                    message["response"] = {"result": preview}
            compacted.append(message)
        return compacted

    def _get_history_note(self, dropped):
        if dropped > 0:
            return (
                f"\n\nSession dir: {self.session_dir} "
                f"({dropped} earlier messages not in context, full log at {self.session_file}). "
                f"Each line is a JSON object with 'role' and 'content'. "
                f"Use shell_execute with a search command (e.g. grep on Unix, findstr on Windows) "
                f"to find relevant history by keyword rather than reading the full file. "
                f"Uploaded files are in {self.files_dir}."
            )
        return (
            f"\n\nSession dir: {self.session_dir} (full history in context). "
            f"Uploaded files are in {self.files_dir}."
        )

    def save_file(self, filename: str, data: bytes) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(self.files_dir, f"{ts}_{filename}")
        with open(path, "wb") as f:
            f.write(data)
        return path

    def reset(self):
        with self._session_lock:
            self._start_new(self.system_prompt)
        print(f"[*] New session: {os.path.basename(self.session_dir)}")
