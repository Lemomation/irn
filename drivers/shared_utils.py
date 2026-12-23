"""Shared helpers for driver-side formatting, macros, and clean regeneration state."""

from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional, Union

from utils.logger import Logger


COMMON_REQUEST_MACRO_ACTIONS: Dict[str, tuple[str, Any]] = {
    # Thinking
    "think": ("deepthink_enabled", True),
    "r1": ("deepthink_enabled", True),
    "nothink": ("deepthink_enabled", False),
    "no_think": ("deepthink_enabled", False),
    "r0": ("deepthink_enabled", False),
    # Search
    "search": ("search_enabled", True),
    "nosearch": ("search_enabled", False),
    "no_search": ("search_enabled", False),
    "no-search": ("search_enabled", False),
    # Send as text file
    "file": ("send_as_text_file", True),
    "sendfile": ("send_as_text_file", True),
    "nofile": ("send_as_text_file", False),
    "no_file": ("send_as_text_file", False),
}

_CLEAN_REGEN_STATE_KEYS = (
    "deepthink_enabled",
    "search_enabled",
    "tools_enabled",
    "send_as_text_file",
    "ui_model",
)
_CLEAN_REGEN_MULTI_SLOT_VERSION = 1
_CLEAN_REGEN_MULTI_SLOT_MAX_ITEMS = 7
_MACRO_PATTERN = re.compile(r"\[\[\s*([a-zA-Z0-9_-]+)\s*\]\]")
_IR2_PATTERN = re.compile(r"\[\[IR2u\]\](.*?)\[\[/IR2u\]\]-\[\[IR2a\]\](.*?)\[\[/IR2a\]\]")
_CLASSIC_PATTERN = re.compile(r'DATA1: "(.*?)"\s*DATA2: "(.*?)"')
_TOKEN_ESTIMATE_PATTERN = re.compile(
    r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]"
    r"|[A-Za-z]+(?:['’][A-Za-z]+)?"
    r"|[0-9]+"
    r"|[^\s\w]+"
    r"|\s+"
)


def make_openai_delta_sse(
    model_name: str,
    content: str = "",
    *,
    reasoning_content: str = "",
    finish_reason: str | None = None,
    chunk_id: str = "chatcmpl-custom",
) -> str:
    """Build an OpenAI-compatible chat completion delta SSE chunk."""
    delta: dict[str, str] = {}
    if reasoning_content:
        delta["reasoning_content"] = reasoning_content
    if content:
        delta["content"] = content

    openai_chunk = {
        "id": chunk_id,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model_name,
        "choices": [
            {
                "index": 0,
                "delta": delta,
                "finish_reason": finish_reason,
            }
        ],
    }
    return f"data: {json.dumps(openai_chunk)}\n\n"


def make_openai_usage_sse(
    model_name: str,
    usage: dict[str, Any],
    *,
    chunk_id: str = "chatcmpl-custom",
) -> str:
    """Build an OpenAI-compatible chat completion usage SSE chunk."""
    openai_chunk = {
        "id": chunk_id,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model_name,
        "choices": [],
        "usage": usage,
    }
    return f"data: {json.dumps(openai_chunk)}\n\n"


def estimate_text_tokens(text: str) -> int:
    """Estimate BPE-style token count from text without external tokenizer packages."""
    if not text:
        return 0

    tokens = 0
    for match in _TOKEN_ESTIMATE_PATTERN.finditer(text):
        piece = match.group(0)
        first = piece[0]
        if first.isspace():
            if len(piece) > 1:
                tokens += (len(piece) + 3) // 4
            continue
        if ("\u3040" <= first <= "\u9fff") or ("\uac00" <= first <= "\ud7af"):
            tokens += 1
        elif first.isalpha():
            tokens += 1 if len(piece) <= 5 else (len(piece) + 3) // 4
        elif first.isdigit():
            tokens += (len(piece) + 2) // 3
        else:
            tokens += (len(piece) + 1) // 2

    return max(1, tokens)


def _extract_content_text_for_tokens(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text_val = item.get("text")
                if isinstance(text_val, str):
                    parts.append(text_val)
        return "\n".join(parts)
    if content is None:
        return ""
    return str(content)


def estimate_openai_usage(
    messages_or_prompt: Any,
    *,
    completion_text: str = "",
    reasoning_text: str = "",
) -> dict[str, Any]:
    """Estimate OpenAI-compatible prompt, completion, and total token counts."""
    prompt_tokens = 0
    if isinstance(messages_or_prompt, str):
        prompt_tokens = estimate_text_tokens(messages_or_prompt)
    elif isinstance(messages_or_prompt, list):
        for msg in messages_or_prompt:
            prompt_tokens += 4  # Approximate per-message framing overhead
            role = str(_get_message_field(msg, "role", "") or "")
            name = str(_get_message_field(msg, "name", "") or "")
            content_text = _extract_content_text_for_tokens(_get_message_field(msg, "content"))
            tool_calls = _get_message_field(msg, "tool_calls")
            tool_call_id = str(_get_message_field(msg, "tool_call_id", "") or "")

            if role:
                prompt_tokens += estimate_text_tokens(role)
            if name:
                prompt_tokens += estimate_text_tokens(name)
            if content_text:
                prompt_tokens += estimate_text_tokens(content_text)
            if tool_call_id:
                prompt_tokens += estimate_text_tokens(tool_call_id)
            if tool_calls:
                try:
                    prompt_tokens += estimate_text_tokens(
                        json.dumps(tool_calls, ensure_ascii=False)
                    )
                except Exception:
                    prompt_tokens += estimate_text_tokens(str(tool_calls))

    visible_tokens = estimate_text_tokens(completion_text) if completion_text else 0
    reasoning_tokens = estimate_text_tokens(reasoning_text) if reasoning_text else 0
    completion_tokens = visible_tokens + reasoning_tokens
    total_tokens = prompt_tokens + completion_tokens

    usage: dict[str, Any] = {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
    }
    if reasoning_tokens > 0:
        usage["completion_tokens_details"] = {"reasoning_tokens": reasoning_tokens}
    return usage


def compute_missing_suffix(emitted: str, candidate: str) -> str:
    """Return the suffix in candidate that has not already been emitted."""
    if not candidate:
        return ""
    if not emitted:
        return candidate
    if candidate.startswith(emitted):
        return candidate[len(emitted) :]

    idx = candidate.rfind(emitted)
    if idx != -1:
        return candidate[idx + len(emitted) :]

    anchor_len = min(200, len(emitted))
    if anchor_len > 0:
        anchor = emitted[-anchor_len:]
        idx = candidate.rfind(anchor)
        if idx != -1:
            return candidate[idx + anchor_len :]

    max_check = min(500, len(emitted), len(candidate))
    for size in range(max_check, 0, -1):
        if emitted.endswith(candidate[:size]):
            return candidate[size:]

    if len(candidate) <= 800:
        return candidate
    return ""


class IncrementalTextAccumulator:
    """Track emitted text while avoiding full-string copies on every append."""

    def __init__(self) -> None:
        self._parts: list[str] = []
        self._length = 0
        self._text_cache: str | None = ""

    @property
    def has_text(self) -> bool:
        return self._length > 0

    @property
    def text(self) -> str:
        if self._text_cache is None:
            self._text_cache = "".join(self._parts)
        return self._text_cache

    def append(self, text: str) -> None:
        piece = str(text or "")
        if not piece:
            return
        self._parts.append(piece)
        self._length += len(piece)
        self._text_cache = None

    def missing_suffix(self, candidate: str) -> str:
        candidate = str(candidate or "")
        if not candidate:
            return ""
        if self._length <= 0:
            return candidate
        if len(candidate) >= self._length and self._candidate_starts_with_parts(candidate):
            return candidate[self._length :]
        return compute_missing_suffix(self.text, candidate)

    def _candidate_starts_with_parts(self, candidate: str) -> bool:
        offset = 0
        for part in self._parts:
            if not candidate.startswith(part, offset):
                return False
            offset += len(part)
        return True


def build_prompt_text_file_payload(
    formatted_message: str,
    *,
    filename: str = "prompt.txt",
) -> dict[str, Any]:
    """Return the shared text-file upload payload used by provider drivers."""
    return {
        "name": filename,
        "mimeType": "text/plain",
        "buffer": str(formatted_message or "").encode("utf-8"),
    }


def clear_clean_regeneration_cache(
    cache_manager: Any,
    message_cache_key: str,
    state_cache_key: str,
) -> None:
    """Clear cached prompt and state entries used by clean-regeneration flows."""
    cache_manager.clear_cache(message_cache_key)
    cache_manager.clear_cache(state_cache_key)


def read_multi_slot_cache_payload(
    cache_manager: Any,
    cache_key: str,
    *,
    log_label: str = "Multi-Slot Cache",
) -> Dict[str, Any]:
    """Load and validate the persisted multi-slot clean-regeneration cache."""
    raw = cache_manager.read_cache(cache_key)
    if raw is None:
        return {"version": _CLEAN_REGEN_MULTI_SLOT_VERSION, "accounts": {}}

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        Logger.warning(f"{log_label}: Cached multi-slot payload is invalid JSON, ignoring.")
        return {"version": _CLEAN_REGEN_MULTI_SLOT_VERSION, "accounts": {}}

    if not isinstance(data, dict):
        return {"version": _CLEAN_REGEN_MULTI_SLOT_VERSION, "accounts": {}}

    raw_accounts = data.get("accounts")
    if not isinstance(raw_accounts, dict):
        raw_accounts = {}

    accounts: Dict[str, List[Dict[str, Any]]] = {}
    for raw_account_key, raw_entries in raw_accounts.items():
        account_key = str(raw_account_key or "").strip()
        if not account_key or not isinstance(raw_entries, list):
            continue

        cleaned_entries: List[Dict[str, Any]] = []
        for raw_entry in raw_entries:
            normalized = _normalize_multi_slot_entry(raw_entry)
            if normalized is not None:
                cleaned_entries.append(normalized)

        if cleaned_entries:
            accounts[account_key] = cleaned_entries[-_CLEAN_REGEN_MULTI_SLOT_MAX_ITEMS :]

    return {
        "version": _CLEAN_REGEN_MULTI_SLOT_VERSION,
        "accounts": accounts,
    }


def write_multi_slot_cache_payload(
    cache_manager: Any,
    cache_key: str,
    payload: Dict[str, Any],
) -> None:
    """Persist the normalized multi-slot clean-regeneration cache."""
    accounts = payload.get("accounts") if isinstance(payload, dict) else {}
    if not isinstance(accounts, dict):
        accounts = {}

    normalized_payload = {
        "version": _CLEAN_REGEN_MULTI_SLOT_VERSION,
        "accounts": accounts,
    }
    cache_manager.write_cache(
        cache_key,
        json.dumps(normalized_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True),
    )


def find_multi_slot_cache_entry(
    payload: Dict[str, Any],
    account_key: str,
    prompt: str,
    state: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Return the newest cached entry that matches the prompt and state."""
    if not isinstance(payload, dict):
        return None

    raw_accounts = payload.get("accounts")
    if not isinstance(raw_accounts, dict):
        return None

    entries = raw_accounts.get(str(account_key or "").strip())
    if not isinstance(entries, list):
        return None

    for entry in reversed(entries):
        if not isinstance(entry, dict):
            continue
        if entry.get("prompt") != prompt:
            continue
        if entry.get("state") != state:
            continue
        normalized = _normalize_multi_slot_entry(entry)
        if normalized is not None:
            return normalized

    return None


def upsert_multi_slot_cache_entry(
    cache_manager: Any,
    cache_key: str,
    account_key: str,
    entry: Dict[str, Any],
    *,
    log_label: str = "Multi-Slot Cache",
) -> None:
    """Insert or replace a cached conversation entry, keeping only the newest slots."""
    normalized_entry = _normalize_multi_slot_entry(entry)
    cache_payload = read_multi_slot_cache_payload(
        cache_manager,
        cache_key,
        log_label=log_label,
    )
    if normalized_entry is None:
        return

    normalized_account_key = str(account_key or "").strip()
    if not normalized_account_key:
        return

    accounts = cache_payload.setdefault("accounts", {})
    raw_entries = accounts.get(normalized_account_key, [])
    if not isinstance(raw_entries, list):
        raw_entries = []

    cleaned_entries: List[Dict[str, Any]] = []
    for raw_entry in raw_entries:
        existing = _normalize_multi_slot_entry(raw_entry)
        if existing is None:
            continue
        if existing["conversation_id"] == normalized_entry["conversation_id"]:
            continue
        cleaned_entries.append(existing)

    cleaned_entries.append(normalized_entry)
    accounts[normalized_account_key] = cleaned_entries[-_CLEAN_REGEN_MULTI_SLOT_MAX_ITEMS :]
    write_multi_slot_cache_payload(cache_manager, cache_key, cache_payload)


def remove_multi_slot_cache_entry(
    cache_manager: Any,
    cache_key: str,
    account_key: str,
    conversation_id: str,
    *,
    log_label: str = "Multi-Slot Cache",
) -> bool:
    """Remove a cached conversation entry and return whether anything changed."""
    normalized_account_key = str(account_key or "").strip()
    normalized_conversation_id = str(conversation_id or "").strip()
    if not normalized_account_key or not normalized_conversation_id:
        return False

    cache_payload = read_multi_slot_cache_payload(
        cache_manager,
        cache_key,
        log_label=log_label,
    )
    accounts = cache_payload.get("accounts")
    if not isinstance(accounts, dict):
        return False

    raw_entries = accounts.get(normalized_account_key)
    if not isinstance(raw_entries, list):
        return False

    kept_entries: List[Dict[str, Any]] = []
    removed = False
    for raw_entry in raw_entries:
        existing = _normalize_multi_slot_entry(raw_entry)
        if existing is None:
            continue
        if existing["conversation_id"] == normalized_conversation_id:
            removed = True
            continue
        kept_entries.append(existing)

    if not removed:
        return False

    if kept_entries:
        accounts[normalized_account_key] = kept_entries
    else:
        accounts.pop(normalized_account_key, None)

    write_multi_slot_cache_payload(cache_manager, cache_key, cache_payload)
    return True


def extract_macro_overrides(
    text: str,
    macro_actions: Dict[str, tuple[str, Any]] | None = None,
) -> tuple[str, Dict[str, Any]]:
    """Strip recognized request macros from text and return the derived overrides.

    Args:
        text: Raw prompt text that may contain ``[[macro]]`` markers.
        macro_actions: Optional provider-specific macro map merged over the shared defaults.

    Returns:
        A tuple of ``(cleaned_text, overrides)`` where ``overrides`` contains the
        request settings implied by any recognized macros.
    """
    if not text:
        return text, {}

    actions = dict(COMMON_REQUEST_MACRO_ACTIONS)
    if macro_actions:
        actions.update(macro_actions)

    overrides: Dict[str, Any] = {}

    def _replace_macro(match: re.Match[str]) -> str:
        macro = (match.group(1) or "").strip().lower()
        action = actions.get(macro)
        if not action:
            return match.group(0)

        key, value = action
        overrides[key] = value
        return ""

    cleaned = _MACRO_PATTERN.sub(_replace_macro, text)
    return cleaned, overrides


def strip_macros_from_messages(
    messages: List[Any],
    macro_actions: Dict[str, tuple[str, Any]] | None = None,
) -> tuple[List[Any], Dict[str, Any]]:
    """Remove request macros from the last user message in a transcript.

    Args:
        messages: Chat messages represented as dict-like or object-like items.
        macro_actions: Optional provider-specific macro map merged over the shared defaults.

    Returns:
        A tuple of ``(messages, overrides)``. The returned message list is copied only
        when a recognized macro is removed from the final user message.
    """
    last_user_index = None
    for idx in range(len(messages) - 1, -1, -1):
        role = _coerce_role(messages[idx])
        if role.strip().lower() == "user":
            last_user_index = idx
            break

    if last_user_index is None:
        return messages, {}

    last_msg = messages[last_user_index]
    content = _get_message_field(last_msg, "content", "")
    overrides: Dict[str, Any] = {}
    cleaned_content: Any = content

    if isinstance(content, str):
        cleaned_content, overrides = extract_macro_overrides(content, macro_actions=macro_actions)
    elif isinstance(content, list):
        new_parts = list(content)
        changed = False
        for part_idx, item in enumerate(content):
            if isinstance(item, str):
                cleaned_item, item_overrides = extract_macro_overrides(item, macro_actions=macro_actions)
                if item_overrides:
                    new_parts[part_idx] = cleaned_item
                    overrides.update(item_overrides)
                    changed = True
            elif isinstance(item, dict) and str(item.get("type") or "").strip().lower() == "text":
                text_val = item.get("text")
                if isinstance(text_val, str):
                    cleaned_item, item_overrides = extract_macro_overrides(text_val, macro_actions=macro_actions)
                    if item_overrides:
                        updated_item = dict(item)
                        updated_item["text"] = cleaned_item
                        new_parts[part_idx] = updated_item
                        overrides.update(item_overrides)
                        changed = True
        if changed:
            cleaned_content = new_parts
    else:
        return messages, {}

    if not overrides:
        return messages, {}

    cleaned_messages = list(messages)
    if isinstance(last_msg, dict):
        updated = dict(last_msg)
        updated["content"] = cleaned_content
        cleaned_messages[last_user_index] = updated
        return cleaned_messages, overrides

    role_value = _get_message_field(last_msg, "role", "")
    name_value = _get_message_field(last_msg, "name")
    updated = {"role": role_value, "content": cleaned_content}
    if name_value is not None:
        updated["name"] = name_value
    cleaned_messages[last_user_index] = updated
    return cleaned_messages, overrides


def split_leading_system_messages(messages: List[Any]) -> tuple[List[Any], List[Any]]:
    """Split a transcript into leading system messages and the remaining messages."""
    split_index = 0
    for msg in messages:
        role = _coerce_role(msg).strip().lower()
        if role != "system":
            break
        split_index += 1

    if split_index <= 0:
        return [], messages

    return list(messages[:split_index]), list(messages[split_index:])


def read_clean_regeneration_state(
    cache_manager: Any,
    state_cache_key: str,
    *,
    log_label: str = "Clean Regeneration",
) -> Optional[Dict[str, Any]]:
    """Load and validate cached clean-regeneration state from the cache manager.

    Args:
        cache_manager: Cache abstraction used by the drivers.
        state_cache_key: Cache key containing the serialized state payload.
        log_label: Label used for warning messages when cached JSON is invalid.

    Returns:
        The normalized state dict when the cache entry is present and valid, otherwise
        ``None``.
    """
    raw = cache_manager.read_cache(state_cache_key)
    if raw is None:
        return None

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        Logger.warning(f"{log_label}: Cached state is invalid JSON, ignoring.")
        return None

    if not isinstance(data, dict):
        return None

    if not all(key in data for key in _CLEAN_REGEN_STATE_KEYS):
        return None

    return {
        "deepthink_enabled": bool(data.get("deepthink_enabled")),
        "search_enabled": bool(data.get("search_enabled")),
        "tools_enabled": bool(data.get("tools_enabled")),
        "send_as_text_file": bool(data.get("send_as_text_file")),
        "ui_model": str(data.get("ui_model") or "").strip(),
    }


def write_clean_regeneration_state(
    cache_manager: Any,
    state_cache_key: str,
    state: Dict[str, Any],
) -> None:
    """Persist the clean-regeneration state subset used for cache comparisons."""
    payload = {
        "deepthink_enabled": bool(state.get("deepthink_enabled")),
        "search_enabled": bool(state.get("search_enabled")),
        "tools_enabled": bool(state.get("tools_enabled")),
        "send_as_text_file": bool(state.get("send_as_text_file")),
        "ui_model": str(state.get("ui_model") or "").strip(),
    }
    cache_manager.write_cache(
        state_cache_key,
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True),
    )


def _coerce_message_text_for_formatting(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                if item:
                    parts.append(item)
            elif isinstance(item, dict):
                item_type = str(item.get("type") or "").strip().lower()
                if item_type == "text":
                    text_val = item.get("text")
                    if isinstance(text_val, str) and text_val:
                        parts.append(text_val)
                elif item_type == "image_url":
                    parts.append("[image]")
                elif item_type == "input_audio":
                    parts.append("[audio]")
        return "\n".join(parts)
    return str(content)


def _format_message_content_with_tools(msg: Any) -> str:
    raw_content = _get_message_field(msg, "content", "")
    text = _coerce_message_text_for_formatting(raw_content)

    role = _coerce_role(msg).strip().lower()
    tool_calls = _get_message_field(msg, "tool_calls")
    if role == "assistant" and isinstance(tool_calls, list) and tool_calls:
        tc_blocks: list[str] = []
        for tc in tool_calls:
            if not isinstance(tc, dict):
                continue
            fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
            name = str(fn.get("name") or "").strip()
            if not name:
                continue
            raw_args = fn.get("arguments", "{}")
            parsed_args: Any = raw_args
            if isinstance(raw_args, str):
                try:
                    parsed_args = json.loads(raw_args)
                except Exception:
                    parsed_args = raw_args
            elif raw_args is None:
                parsed_args = {}
            payload = {"name": name, "arguments": parsed_args}
            tc_blocks.append(
                f"<tool_call>\n{json.dumps(payload, ensure_ascii=False)}\n</tool_call>"
            )
        if tc_blocks:
            joined_blocks = "\n".join(tc_blocks)
            text = f"{text}\n{joined_blocks}".strip() if text.strip() else joined_blocks

    if role == "tool":
        tool_name = str(_get_message_field(msg, "name", "") or "").strip()
        call_id = str(_get_message_field(msg, "tool_call_id", "") or "").strip()
        header_parts: list[str] = []
        if tool_name:
            header_parts.append(f'name="{tool_name}"')
        if call_id:
            header_parts.append(f'call_id="{call_id}"')
        attrs = (" " + " ".join(header_parts)) if header_parts else ""
        return f"<tool_response{attrs}>\n{text}\n</tool_response>"

    return text


def format_messages(config_manager: Any, messages: Union[str, List[Any]]) -> str:
    """Render messages through the configurable formatting pipeline.

    Args:
        config_manager: Configuration source for formatting flags, templates, and
            injection settings.
        messages: Either a raw prompt string or a chat transcript.

    Returns:
        The formatted prompt text that should be sent to the provider UI.
    """
    apply_formatting = config_manager.get_setting("formatting", "apply_formatting")

    if not apply_formatting:
        if isinstance(messages, list):
            formatted_parts = []
            for msg in messages:
                role = _get_message_field(msg, "role", "")
                content = _format_message_content_with_tools(msg)
                formatted_parts.append(f"{role}: {content}")
            return "\n".join(formatted_parts)
        return messages

    user_name, char_name = _resolve_display_names(config_manager, messages)

    template = config_manager.get_setting("formatting", "formatting_template") or ""
    divider = config_manager.get_setting("formatting", "formatting_divider") or ""
    template = str(template).replace("\\n", "\n")
    divider = str(divider).replace("\\n", "\n")

    formatted_parts = []
    if isinstance(messages, list):
        use_msg_objects = bool(config_manager.get_setting("formatting", "enable_msg_objects"))
        for msg in messages:
            role_raw = _get_message_field(msg, "role", "")
            content = _format_message_content_with_tools(msg)
            msg_name = _get_message_name(msg) if use_msg_objects else None

            display_role = "System"
            display_name = "System"
            if role_raw == "user":
                display_role = "User"
                display_name = msg_name if msg_name else user_name
            elif role_raw == "assistant":
                display_role = "Character"
                display_name = msg_name if msg_name else char_name
            elif role_raw == "tool":
                display_role = "Tool"
                display_name = msg_name if msg_name else "Tool"

            part = (
                str(template)
                .replace("{{name}}", str(display_name))
                .replace("{{role}}", str(display_role))
                .replace("{{content}}", str(content))
            )
            formatted_parts.append(part)
    else:
        part = (
            str(template)
            .replace("{{name}}", user_name)
            .replace("{{role}}", "User")
            .replace("{{content}}", str(messages))
        )
        formatted_parts.append(part)

    final_message = divider.join(formatted_parts)
    injection_pos = config_manager.get_setting("formatting", "injection_position")
    injection_content = config_manager.get_setting("formatting", "injection_content")
    if injection_content:
        rendered_injection = _render_injection(str(injection_content), user_name, char_name)
        if injection_pos == "Before":
            final_message = rendered_injection + "\n" + final_message
        else:
            final_message = final_message + "\n" + rendered_injection

    return final_message


def format_request_messages(config_manager: Any, messages: Union[str, List[Any]]) -> str:
    """Render a provider request payload with text-completion passthrough.

    Chat transcripts still use the normal formatting pipeline. Raw strings are treated
    as `/v1/completions` prompts and are sent unchanged so chat-only formatting layers
    do not rewrite them.
    """
    if isinstance(messages, str):
        return messages
    return format_messages(config_manager, messages)


def _extract_message_media_parts(msg: Any) -> list[dict[str, Any]]:
    raw_content = _get_message_field(msg, "content", "")
    role = _coerce_role(msg).strip().lower()
    parts: list[dict[str, Any]] = []

    if isinstance(raw_content, list):
        for item in raw_content:
            if isinstance(item, str):
                if item:
                    parts.append({"kind": "text", "text": item})
                continue
            if not isinstance(item, dict):
                continue

            item_type = str(item.get("type") or "").strip().lower()
            if item_type == "text":
                text_val = item.get("text")
                if isinstance(text_val, str) and text_val:
                    parts.append({"kind": "text", "text": text_val})
            elif item_type == "image_url":
                img_obj = item.get("image_url")
                url = img_obj.get("url") if isinstance(img_obj, dict) else img_obj
                if isinstance(url, str) and url.strip():
                    parts.append({"kind": "image", "url": url.strip()})
            elif item_type == "input_audio":
                audio_obj = item.get("input_audio")
                if isinstance(audio_obj, dict):
                    data_b64 = str(audio_obj.get("data") or "").strip()
                    fmt = str(audio_obj.get("format") or "wav").strip().lower() or "wav"
                    if data_b64:
                        parts.append({"kind": "image", "url": f"data:audio/{fmt};base64,{data_b64}"})
    elif raw_content is not None:
        text_val = str(raw_content)
        if text_val:
            parts.append({"kind": "text", "text": text_val})

    tool_calls = _get_message_field(msg, "tool_calls")
    if role == "assistant" and isinstance(tool_calls, list) and tool_calls:
        tc_blocks: list[str] = []
        for tc in tool_calls:
            if not isinstance(tc, dict):
                continue
            fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
            name = str(fn.get("name") or "").strip()
            if not name:
                continue
            raw_args = fn.get("arguments", "{}")
            parsed_args: Any = raw_args
            if isinstance(raw_args, str):
                try:
                    parsed_args = json.loads(raw_args)
                except Exception:
                    parsed_args = raw_args
            elif raw_args is None:
                parsed_args = {}
            payload = {"name": name, "arguments": parsed_args}
            tc_blocks.append(f"<tool_call>\n{json.dumps(payload, ensure_ascii=False)}\n</tool_call>")
        if tc_blocks:
            joined = "\n".join(tc_blocks)
            if parts and parts[-1]["kind"] == "text":
                parts[-1]["text"] = f"{parts[-1]['text']}\n{joined}" if parts[-1]["text"].strip() else joined
            else:
                parts.append({"kind": "text", "text": joined})

    if role == "tool":
        tool_name = str(_get_message_field(msg, "name", "") or "").strip()
        call_id = str(_get_message_field(msg, "tool_call_id", "") or "").strip()
        header_parts: list[str] = []
        if tool_name:
            header_parts.append(f'name="{tool_name}"')
        if call_id:
            header_parts.append(f'call_id="{call_id}"')
        attrs = (" " + " ".join(header_parts)) if header_parts else ""
        parts = [
            {"kind": "text", "text": f"<tool_response{attrs}>\n"},
            *parts,
            {"kind": "text", "text": "\n</tool_response>"},
        ]

    return parts


def format_request_segments(
    config_manager: Any,
    messages: Union[str, List[Any]],
    *,
    name_source_messages: Optional[List[Any]] = None,
    include_injection: bool = True,
) -> Optional[list[dict[str, Any]]]:
    """
    If `messages` contains inline images/media, render an ordered list of
    coalesced text & media segments (`{"kind": "text", "text": ...}` /
    `{"kind": "image", "url": ...}`). Returns None for text-only requests.
    """
    if not isinstance(messages, list):
        return None

    per_message_parts: list[tuple[Any, list[dict[str, Any]]]] = []
    has_media = False
    for msg in messages:
        parts = _extract_message_media_parts(msg)
        if any(p.get("kind") != "text" for p in parts):
            has_media = True
        per_message_parts.append((msg, parts))

    if not has_media:
        return None

    apply_formatting = bool(config_manager.get_setting("formatting", "apply_formatting"))
    name_source = name_source_messages if name_source_messages is not None else messages
    user_name, char_name = _resolve_display_names(config_manager, name_source)

    if apply_formatting:
        template = str(config_manager.get_setting("formatting", "formatting_template") or "").replace("\\n", "\n")
        divider = str(config_manager.get_setting("formatting", "formatting_divider") or "").replace("\\n", "\n")
        use_msg_objects = bool(config_manager.get_setting("formatting", "enable_msg_objects"))
    else:
        template = ""
        divider = "\n"
        use_msg_objects = False

    raw_segments: list[dict[str, Any]] = []
    for idx, (msg, parts) in enumerate(per_message_parts):
        if idx > 0 and divider:
            raw_segments.append({"kind": "text", "text": divider})

        role_raw = _get_message_field(msg, "role", "")
        if not apply_formatting:
            raw_segments.append({"kind": "text", "text": f"{role_raw}: "})
            raw_segments.extend(parts)
            continue

        msg_name = _get_message_name(msg) if use_msg_objects else None
        display_role = "System"
        display_name = "System"
        if role_raw == "user":
            display_role = "User"
            display_name = msg_name if msg_name else user_name
        elif role_raw == "assistant":
            display_role = "Character"
            display_name = msg_name if msg_name else char_name
        elif role_raw == "tool":
            display_role = "Tool"
            display_name = msg_name if msg_name else "Tool"

        if "{{content}}" in template:
            prefix_tmpl, suffix_tmpl = template.split("{{content}}", 1)
            prefix = prefix_tmpl.replace("{{name}}", str(display_name)).replace("{{role}}", str(display_role))
            suffix = suffix_tmpl.replace("{{name}}", str(display_name)).replace("{{role}}", str(display_role))
            if prefix:
                raw_segments.append({"kind": "text", "text": prefix})
            raw_segments.extend(parts)
            if suffix:
                raw_segments.append({"kind": "text", "text": suffix})
        else:
            rendered = template.replace("{{name}}", str(display_name)).replace("{{role}}", str(display_role))
            if rendered:
                raw_segments.append({"kind": "text", "text": rendered})
            raw_segments.extend(p for p in parts if p.get("kind") != "text")

    if include_injection and apply_formatting:
        injection_pos = config_manager.get_setting("formatting", "injection_position")
        injection_content = config_manager.get_setting("formatting", "injection_content")
        if injection_content:
            rendered_injection = _render_injection(str(injection_content), user_name, char_name)
            if rendered_injection:
                if injection_pos == "Before":
                    raw_segments.insert(0, {"kind": "text", "text": rendered_injection + "\n"})
                else:
                    raw_segments.append({"kind": "text", "text": "\n" + rendered_injection})

    coalesced: list[dict[str, Any]] = []
    for seg in raw_segments:
        if seg.get("kind") == "text":
            txt = str(seg.get("text") or "")
            if not txt:
                continue
            if coalesced and coalesced[-1].get("kind") == "text":
                coalesced[-1]["text"] += txt
            else:
                coalesced.append({"kind": "text", "text": txt})
        else:
            coalesced.append(seg)

    return [
        seg for seg in coalesced
        if seg.get("kind") != "text" or str(seg.get("text") or "").strip() != ""
    ]


def resolve_rendered_injection(
    config_manager: Any,
    messages: Union[str, List[Any]],
) -> tuple[str, str]:
    """Return the configured injection position and its rendered text."""
    if not config_manager.get_setting("formatting", "apply_formatting"):
        return "", ""

    injection_pos = str(config_manager.get_setting("formatting", "injection_position") or "")
    injection_content = config_manager.get_setting("formatting", "injection_content")
    if not injection_content:
        return injection_pos, ""

    user_name, char_name = _resolve_display_names(config_manager, messages)
    rendered_injection = _render_injection(str(injection_content), user_name, char_name)
    return injection_pos, rendered_injection


def _coerce_role(message: Any) -> str:
    """Return a message role as a string regardless of message object shape."""
    role = _get_message_field(message, "role", "")
    return str(role or "")


def _get_message_field(message: Any, key: str, default: Any = None) -> Any:
    """Read a field from either an object-like or dict-like message payload."""
    try:
        value = getattr(message, key)
    except Exception:
        value = None

    if value is not None:
        return value
    if isinstance(message, dict):
        return message.get(key, default)
    return default


def _get_message_name(message: Any) -> Any:
    """Return the preferred display name stored on a message, if any."""
    name_value = _get_message_field(message, "name")
    if name_value:
        return name_value
    return _get_message_field(message, "irp-next")


def _resolve_display_names(config_manager: Any, messages: Union[str, List[Any]]) -> tuple[str, str]:
    """Resolve user and assistant display names for formatting and injections."""
    user_name = "User"
    char_name = "Character"
    msgs_to_scan = messages if isinstance(messages, list) else []

    if config_manager.get_setting("formatting", "enable_msg_objects"):
        for msg in msgs_to_scan:
            role = _get_message_field(msg, "role", "")
            name = _get_message_name(msg)
            if name:
                if role == "user":
                    user_name = name
                elif role == "assistant":
                    char_name = name

    enable_ir2 = config_manager.get_setting("formatting", "enable_ir2")
    enable_classic = config_manager.get_setting("formatting", "enable_classic_irp")
    if enable_ir2 or enable_classic:
        for msg in msgs_to_scan:
            role = _get_message_field(msg, "role", "")
            content = _get_message_field(msg, "content", "")
            if role != "system":
                continue

            if enable_ir2:
                ir2_match = _IR2_PATTERN.search(str(content))
                if ir2_match:
                    user_name = ir2_match.group(1)
                    char_name = ir2_match.group(2)

            if enable_classic:
                classic_match = _CLASSIC_PATTERN.search(str(content))
                if classic_match:
                    char_name = classic_match.group(1)
                    user_name = classic_match.group(2)

    return user_name, char_name


def _render_injection(text: str, user_name: str, char_name: str) -> str:
    """Expand supported user and assistant placeholders in an injection snippet."""
    rendered = "" if text is None else str(text)
    rendered = rendered.replace("{{user}}", user_name)
    rendered = rendered.replace("{{char}}", char_name)
    rendered = rendered.replace("{username}", user_name)
    rendered = rendered.replace("{asstname}", char_name)
    rendered = rendered.replace("{{username}}", user_name)
    rendered = rendered.replace("{{asstname}}", char_name)
    return rendered


def _normalize_multi_slot_entry(entry: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(entry, dict):
        return None

    conversation_id = str(entry.get("conversation_id") or "").strip()
    conversation_url = str(entry.get("conversation_url") or "").strip()
    prompt = entry.get("prompt")
    state = entry.get("state")

    if not conversation_id or not conversation_url:
        return None
    if not isinstance(prompt, str) or not isinstance(state, dict):
        return None

    return {
        "conversation_id": conversation_id,
        "conversation_url": conversation_url,
        "prompt": prompt,
        "state": dict(state),
    }
