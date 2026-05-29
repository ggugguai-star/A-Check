"""GitHub Releases 기반 자동 업데이트 확인."""
from __future__ import annotations
import threading
import urllib.request
import json


def _parse_version(v: str) -> tuple[int, ...]:
    """'v1.2.3' 또는 '1.2.3' → (1, 2, 3)"""
    try:
        return tuple(int(x) for x in v.lstrip("v").split("."))
    except ValueError:
        return (0,)


def check_update(owner: str, repo: str, current: str, callback) -> None:
    """백그라운드 스레드에서 GitHub Releases 최신 버전 확인.

    새 버전이 있을 때만 callback(version: str, html_url: str) 호출.
    네트워크 오류·타임아웃은 조용히 무시한다.
    """
    def _worker():
        try:
            api_url = (
                f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
            )
            req = urllib.request.Request(
                api_url,
                headers={
                    "User-Agent": f"{repo}-updater",
                    "Accept": "application/vnd.github+json",
                },
            )
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode())

            tag = data.get("tag_name", "")
            if not tag:
                return

            latest  = _parse_version(tag)
            current_ = _parse_version(current)

            if latest > current_:
                html_url = data.get(
                    "html_url",
                    f"https://github.com/{owner}/{repo}/releases/latest",
                )
                callback(tag.lstrip("v"), html_url)
        except Exception:
            pass  # 네트워크 없음, 타임아웃 등 — 조용히 무시

    threading.Thread(target=_worker, daemon=True).start()
