#!/usr/bin/env python3
"""Small, dependency-free HTTP client used by the Float API skills."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


DEFAULT_BASE_URL = "http://127.0.0.1:8000"


def _parse_key_value(value: str, *, separator: str, label: str) -> tuple[str, str]:
    if separator not in value:
        raise argparse.ArgumentTypeError(
            f"{label} must contain {separator!r}: {value!r}"
        )
    key, item_value = value.split(separator, 1)
    key = key.strip()
    if not key:
        raise argparse.ArgumentTypeError(f"{label} name cannot be empty")
    return key, item_value.strip()


def _query(value: str) -> tuple[str, str]:
    return _parse_key_value(value, separator="=", label="query")


def _header(value: str) -> tuple[str, str]:
    return _parse_key_value(value, separator=":", label="header")


def _candidate_state_paths(explicit_path: str | None) -> Iterable[tuple[Path, str]]:
    if explicit_path:
        yield Path(explicit_path).expanduser(), "--dev-state"
        return

    env_path = os.environ.get("FLOAT_DEV_STATE_PATH")
    if env_path:
        yield Path(env_path).expanduser(), "FLOAT_DEV_STATE_PATH"
        return

    cwd = Path.cwd().resolve()
    for directory in (cwd, *cwd.parents):
        yield directory / ".dev_state.json", "nearest .dev_state.json"


def _process_is_running(value: object) -> bool:
    try:
        pid = int(value)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False

    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            process_query_limited_information = 0x1000
            still_active = 259
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.OpenProcess.argtypes = [
                wintypes.DWORD,
                wintypes.BOOL,
                wintypes.DWORD,
            ]
            kernel32.OpenProcess.restype = wintypes.HANDLE
            kernel32.GetExitCodeProcess.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(wintypes.DWORD),
            ]
            kernel32.GetExitCodeProcess.restype = wintypes.BOOL
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle.restype = wintypes.BOOL
            handle = kernel32.OpenProcess(
                process_query_limited_information,
                False,
                wintypes.DWORD(pid),
            )
            if not handle:
                return False
            try:
                exit_code = wintypes.DWORD()
                if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    return False
                return exit_code.value == still_active
            finally:
                kernel32.CloseHandle(handle)
        except Exception:
            return False

    try:
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    return True


def _validate_state_processes(state: dict, path: Path) -> None:
    if state.get("launcher_running") is False:
        raise ValueError(f"{path} records a stopped Float launcher")

    processes = state.get("processes")
    backend = processes.get("backend") if isinstance(processes, dict) else None
    if isinstance(backend, dict) and backend.get("running") is False:
        raise ValueError(f"{path} records a stopped Float backend")

    recorded: list[tuple[str, object]] = []
    if state.get("launcher_pid") is not None:
        recorded.append(("launcher", state.get("launcher_pid")))
    if isinstance(backend, dict) and backend.get("pid") is not None:
        recorded.append(("backend", backend.get("pid")))
    for label, pid in recorded:
        if not _process_is_running(pid):
            raise ValueError(
                f"{path} is stale: recorded {label} PID {pid!r} is not running. "
                "Verify the intended checkout, then start it or pass --base-url "
                "explicitly."
            )


def _base_url_from_state(path: Path) -> str:
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not read {path}: {exc}") from exc

    if not isinstance(state, dict):
        raise ValueError(f"{path} must contain a JSON object")
    _validate_state_processes(state, path)

    explicit_url = state.get("backend_url")
    if isinstance(explicit_url, str) and explicit_url.strip():
        return explicit_url.strip().rstrip("/")

    port = state.get("backend_port")
    try:
        port = int(port)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{path} does not contain a valid backend_port") from exc
    if not 1 <= port <= 65535:
        raise ValueError(f"{path} contains an invalid backend_port: {port}")

    host = str(state.get("backend_host") or "127.0.0.1").strip()
    if host in {"0.0.0.0", "::", "[::]"}:
        host = "127.0.0.1"
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    return f"http://{host}:{port}"


def _resolve_base_url(args: argparse.Namespace) -> tuple[str, str]:
    if args.base_url:
        return args.base_url.rstrip("/"), "--base-url"

    env_url = os.environ.get("FLOAT_API_BASE_URL")
    if env_url:
        return env_url.rstrip("/"), "FLOAT_API_BASE_URL"

    state_error: str | None = None
    for path, source in _candidate_state_paths(args.dev_state):
        if not path.is_file():
            continue
        try:
            return _base_url_from_state(path), f"{source} ({path})"
        except ValueError as exc:
            state_error = str(exc)
            break

    if state_error:
        raise ValueError(state_error)
    if args.dev_state or os.environ.get("FLOAT_DEV_STATE_PATH"):
        requested = args.dev_state or os.environ["FLOAT_DEV_STATE_PATH"]
        raise ValueError(f"Float dev-state file does not exist: {requested}")
    return DEFAULT_BASE_URL, "default"


def _build_url(base_url: str, path: str, query: list[tuple[str, str]]) -> str:
    parsed = urlsplit(path)
    if parsed.scheme in {"http", "https"}:
        url = path
    else:
        url = f"{base_url}/{path.lstrip('/')}"
    if query:
        joiner = "&" if "?" in url else "?"
        url = f"{url}{joiner}{urlencode(query)}"
    return url


def _load_body(args: argparse.Namespace) -> bytes | None:
    if args.json_text is None and args.json_file is None:
        return None
    if args.json_file is not None:
        if args.json_file == "-":
            source = "stdin"
            # Windows PowerShell 5.1 prefixes native-command pipeline text with
            # a UTF-8 BOM. Depending on stdin's locale, Python can expose it as
            # U+FEFF or as the three decoded byte characters.
            raw = sys.stdin.read()
            if raw.startswith("\ufeff"):
                raw = raw[1:]
            elif raw.startswith("\xef\xbb\xbf"):
                raw = raw[3:]
        else:
            source_path = Path(args.json_file)
            source = str(source_path)
            try:
                raw = source_path.read_text(encoding="utf-8-sig")
            except OSError as exc:
                raise ValueError(
                    f"could not read JSON payload {source}: {exc}"
                ) from exc
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON payload from {source}: {exc}") from exc
    else:
        try:
            value = json.loads(args.json_text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid --json payload: {exc}") from exc
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def _print_body(body: bytes, content_type: str, *, raw: bool) -> None:
    text = body.decode("utf-8", errors="replace")
    if not text:
        return
    looks_like_json = "json" in content_type.lower() or text.lstrip().startswith(
        ("{", "[")
    )
    if not raw and looks_like_json:
        try:
            print(json.dumps(json.loads(text), indent=2, ensure_ascii=False))
            return
        except json.JSONDecodeError:
            pass
    print(text)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Call a running Float backend with a JSON-oriented HTTP request."
    )
    parser.add_argument("method", help="HTTP method, for example GET or POST")
    parser.add_argument("path", help="Float route such as /api/health, or a full URL")
    parser.add_argument(
        "--base-url", help="Backend origin; overrides all auto-detection"
    )
    parser.add_argument(
        "--dev-state", help="Path to the target checkout's .dev_state.json"
    )
    parser.add_argument(
        "--query",
        action="append",
        default=[],
        type=_query,
        metavar="KEY=VALUE",
        help="Query item; repeat for multiple values",
    )
    parser.add_argument(
        "--header",
        action="append",
        default=[],
        type=_header,
        metavar="NAME:VALUE",
        help="Request header; repeat as needed",
    )
    payload = parser.add_mutually_exclusive_group()
    payload.add_argument("--json", dest="json_text", help="Inline JSON request body")
    payload.add_argument(
        "--json-file",
        help="UTF-8 JSON request body file, or - to read JSON from stdin",
    )
    parser.add_argument(
        "--expect-status",
        action="append",
        type=int,
        help="Allowed status code; repeat to allow alternatives (default: any 2xx)",
    )
    parser.add_argument(
        "--timeout", type=float, default=30.0, help="Timeout in seconds"
    )
    parser.add_argument("--raw", action="store_true", help="Do not pretty-print JSON")
    parser.add_argument(
        "--body-only",
        action="store_true",
        help="Suppress the HTTP status line for programmatic response parsing",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)

    try:
        base_url, source = _resolve_base_url(args)
        body = _load_body(args)
    except ValueError as exc:
        parser.error(str(exc))

    url = _build_url(base_url, args.path, args.query)
    headers = {name: value for name, value in args.header}
    headers.setdefault("Accept", "application/json")
    if body is not None:
        headers.setdefault("Content-Type", "application/json; charset=utf-8")
    request = Request(url, data=body, headers=headers, method=args.method.upper())

    try:
        response = urlopen(request, timeout=args.timeout)
        status = response.status
        reason = response.reason
        response_body = response.read()
        content_type = response.headers.get("Content-Type", "")
    except HTTPError as exc:
        status = exc.code
        reason = exc.reason
        response_body = exc.read()
        content_type = exc.headers.get("Content-Type", "")
    except (URLError, TimeoutError, OSError) as exc:
        print(f"Float request failed: {exc}", file=sys.stderr)
        print(f"Target: {url} (from {source})", file=sys.stderr)
        if ".dev_state.json" in source:
            print(
                "The recorded port may be stale; probe it or pass --base-url "
                "for the intended instance.",
                file=sys.stderr,
            )
        return 3

    if not args.body_only:
        print(f"HTTP {status} {reason}")
    _print_body(response_body, content_type, raw=args.raw)

    expected = set(args.expect_status or [])
    ok = status in expected if expected else 200 <= status < 300
    if not ok:
        expectation = sorted(expected) if expected else ["2xx"]
        print(
            f"Unexpected status; expected {expectation}. Target: {url}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
