from pathlib import Path

import argparse
import re
import requests
import sys
import json

PACKAGE_DIR = Path(__file__).resolve().parent

with open(PACKAGE_DIR / "settings.json", "r", encoding="utf-8") as spec:
    settings = json.load(spec)
    OLLAMA_URL = settings["OLLAMA_URL"]
    MODEL = settings["MODEL"]

with open(PACKAGE_DIR / "PROMPT.md", "r", encoding="utf-8") as f:
    SYSTEM_PROMPT = f.read()

def read_input(args: argparse.Namespace) -> str:
    """Get the draft prompt from the CLI args, a file, or stdin."""
    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as fh:
                return fh.read().strip()
        except OSError as exc:
            sys.exit(f"error: cannot read {args.file}: {exc}")
    if args.prompt:
        return " ".join(args.prompt).strip()
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    sys.exit("error: no input. Pass a prompt, use --file, or pipe text via stdin.")


def clean(output: str, original: str) -> str:
    """Strip artifacts small models tend to add around the rewrite."""
    text = re.sub(r"<think>.*?</think>", "", output, flags=re.DOTALL).strip()
    text = re.sub(r"</?input>", "", text).strip()
    text = re.sub(r"^(rewrite|rewritten( prompt)?)\s*:\s*", "", text, flags=re.IGNORECASE)

    # Unwrap a code fence the model added (only if the draft had none).
    if "```" not in original and text.startswith("```") and text.endswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1]).strip()

    # Unwrap surrounding quotes the model added (only if the draft had none).
    if (
        len(text) > 1
        and text[0] == text[-1]
        and text[0] in "\"'"
        and not original.startswith(text[0])
    ):
        text = text[1:-1].strip()

    return text


def rephrase(text: str, url: str, model: str, temperature: float, max_tokens: int, timeout: int
             ) -> str:
    payload = {
        "model": model,
        "system": SYSTEM_PROMPT.strip(),
        "prompt": f"<input>\n{text}\n</input>",
        "stream": False,
        "options": {"temperature": temperature, "num_predict": max_tokens},
    }

    try:
        resp = requests.post(url, json=payload, timeout=timeout)
    except requests.exceptions.ConnectionError:
        sys.exit(f"error: cannot reach Ollama at {url}. Is `ollama serve` running?")
    except requests.exceptions.Timeout:
        sys.exit(f"error: request timed out after {timeout}s.")

    if not resp.ok:
        try:
            detail = resp.json().get("error", resp.text)
        except ValueError:
            detail = resp.text
        hint = f" (try `ollama pull {model}`)" if resp.status_code == 404 else ""
        sys.exit(f"error: Ollama returned {resp.status_code}: {detail}{hint}")

    data = resp.json()
    if data.get("done_reason") == "length":
        print(
            "warning: output hit the token limit and may be cut off; "
            "raise --max-tokens.",
            file=sys.stderr,
        )

    result = clean(data.get("response", ""), text)
    
    # fall back to the original rather than emitting an empty rewrite.
    return result or text


def main() -> int:
    parser = argparse.ArgumentParser(description="Rephrase a prompt")
    parser.add_argument("prompt", nargs="*", help="draft prompt (or use --file / stdin)")
    parser.add_argument("-f", "--file", help="read the draft prompt from a file")
    parser.add_argument("-m", "--model", default=MODEL, help=f"Ollama model (default: {MODEL})")
    parser.add_argument("-u", "--url", default=OLLAMA_URL, help="Ollama /api/generate URL")
    parser.add_argument(
        "-t", "--temperature", type=float, default=0.3,
        help="sampling temperature (default: 0.3)",
    )
    parser.add_argument(
        "--max-tokens", type=int, default=2048,
        help="max tokens to generate (default: 2048)",
    )
    parser.add_argument(
        "--timeout", type=int, default=120,
        help="request timeout in seconds (default: 120)",
    )
    args = parser.parse_args()

    text = read_input(args)
    if not text:
        sys.exit("error: input is empty.")

    print(rephrase(text, args.url, args.model, args.temperature, args.max_tokens, args.timeout))
    return 0


if __name__ == "__main__":
    sys.exit(main())