import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import ollama

CONFIG_FILE = Path(__file__).parent / "config.json"
with open(CONFIG_FILE, "r") as f:
    CONFIG = json.load(f)

CLIENT = ollama.Client(host=CONFIG["ollama"]["host"])

LOG_DIR = Path(__file__).parent / CONFIG["logging"]["log_dir"]
LOG_FILE = Path(__file__).parent / CONFIG["logging"]["log_file"]
HISTORY_FILE = Path(__file__).parent / CONFIG["session"]["history_file"]
LOG_DIR.mkdir(exist_ok=True)


def timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def session_log_file() -> Path:
    return LOG_DIR / f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"


def load_history() -> list[dict]:
    if CONFIG["session"]["save_history"] and HISTORY_FILE.exists():
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_history(history: list[dict]) -> None:
    if not CONFIG["session"]["save_history"]:
        return
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def log_event(session_log: list, role: str, content: str, metadata: dict = None) -> None:
    if not CONFIG["logging"]["enabled"]:
        return
    entry = {
        "timestamp": timestamp(),
        "role": role,
        "content": content,
    }
    if metadata:
        entry["metadata"] = metadata
    session_log.append(entry)


def save_session_log(session_log: list, log_path: Path) -> None:
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(session_log, f, ensure_ascii=False, indent=2)


def count_tokens_approx(text: str) -> int:
    return max(1, len(text) // 4)


def print_header() -> None:
    if CONFIG["ui"]["clear_on_start"]:
        os.system("cls" if os.name == "nt" else "clear")
    print("=" * 60)
    print("  Claude-Qwen  |  Local AI via Ollama + qwen2.5:14b")
    print("  Running on CPU  |  Intel i5-1035G1  |  16GB RAM")
    print("=" * 60)
    print('  Type "exit" or "quit" to stop.')
    print('  Type "clear" to reset conversation history.')
    print('  Type "logs" to see the current session log path.')
    print("=" * 60)
    print()


def stream_response(
    model: str,
    messages: list[dict],
    options: dict,
    bot_prefix: str,
    session_log: list,
) -> str:
    print(f"\n{bot_prefix}: ", end="", flush=True)
    full_response = ""
    start = time.time()

    try:
        stream = CLIENT.chat(
            model=model,
            messages=messages,
            options=options,
            stream=True,
        )
        for chunk in stream:
            token = chunk["message"]["content"]
            print(token, end="", flush=True)
            full_response += token
    except Exception as e:
        error_msg = f"[Error communicating with Ollama: {e}]"
        print(error_msg)
        return error_msg

    elapsed = time.time() - start
    tokens_approx = count_tokens_approx(full_response)

    print()
    if CONFIG["ui"]["show_response_time"] or CONFIG["ui"]["show_token_count"]:
        stats = []
        if CONFIG["ui"]["show_response_time"]:
            stats.append(f"{elapsed:.1f}s")
        if CONFIG["ui"]["show_token_count"]:
            stats.append(f"~{tokens_approx} tokens")
        print(f"  [{' | '.join(stats)}]")

    log_event(
        session_log,
        role="assistant",
        content=full_response,
        metadata={"elapsed_seconds": round(elapsed, 2), "tokens_approx": tokens_approx},
    )
    return full_response


def main() -> None:
    model = CONFIG["ollama"]["model"]
    options = CONFIG["ollama"]["options"]
    user_prefix = CONFIG["ui"]["user_prefix"]
    bot_prefix = CONFIG["ui"]["bot_prefix"]
    max_history = CONFIG["session"]["max_history"]

    session_log: list[dict] = []
    log_path = session_log_file()
    conversation: list[dict] = load_history()

    print_header()
    print(f"  Session log: {log_path}")
    print()

    while True:
        try:
            user_input = input(f"{user_prefix}: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nSession ended.")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit"):
            print("Session ended.")
            break

        if user_input.lower() == "clear":
            conversation = []
            session_log = []
            log_path = session_log_file()
            print("  [Conversation history cleared.]\n")
            continue

        if user_input.lower() == "logs":
            print(f"  [Session log: {log_path}]\n")
            continue

        sent_tokens = count_tokens_approx(user_input)
        log_event(
            session_log,
            role="user",
            content=user_input,
            metadata={"tokens_approx": sent_tokens},
        )

        conversation.append({"role": "user", "content": user_input})

        if len(conversation) > max_history:
            conversation = conversation[-max_history:]

        response = stream_response(model, conversation, options, bot_prefix, session_log)
        print()

        conversation.append({"role": "assistant", "content": response})
        save_history(conversation)
        save_session_log(session_log, log_path)


if __name__ == "__main__":
    main()
