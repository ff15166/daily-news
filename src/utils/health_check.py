"""源健康检查模块 — 追踪每个源的健康状态"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class SourceHealthTracker:
    """追踪每个源的健康状态，用于智能调度"""

    def __init__(self, cache_file: str = "output/.source_health.json"):
        self.cache_file = Path(cache_file)
        self.data: dict[str, dict] = self._load()

    def _load(self) -> dict:
        if self.cache_file.exists():
            try:
                return json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return {}
        return {}

    def _save(self):
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self.cache_file.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def record_success(self, source_id: str, response_time_ms: float):
        now = datetime.now(timezone.utc).isoformat()
        entry = self.data.setdefault(source_id, {
            "consecutive_failures": 0,
            "total_requests": 0,
            "successful_requests": 0,
            "response_times": [],
        })
        entry["last_success"] = now
        entry["consecutive_failures"] = 0
        entry["total_requests"] = entry.get("total_requests", 0) + 1
        entry["successful_requests"] = entry.get("successful_requests", 0) + 1
        entry["response_times"] = (entry.get("response_times", []) + [response_time_ms])[-50:]
        self._save()

    def record_failure(self, source_id: str):
        now = datetime.now(timezone.utc).isoformat()
        entry = self.data.setdefault(source_id, {
            "consecutive_failures": 0,
            "total_requests": 0,
            "successful_requests": 0,
            "response_times": [],
        })
        entry["last_failure"] = now
        entry["consecutive_failures"] = entry.get("consecutive_failures", 0) + 1
        entry["total_requests"] = entry.get("total_requests", 0) + 1
        self._save()

    def get_health(self, source_id: str) -> dict:
        """获取源健康状态"""
        entry = self.data.get(source_id, {})
        total = entry.get("total_requests", 0)
        success = entry.get("successful_requests", 0)
        response_times = entry.get("response_times", [])

        return {
            "source_id": source_id,
            "consecutive_failures": entry.get("consecutive_failures", 0),
            "success_rate": (success / total * 100) if total > 0 else 100.0,
            "avg_response_time_ms": (
                sum(response_times) / len(response_times)
                if response_times
                else 0
            ),
            "last_success": entry.get("last_success"),
            "last_failure": entry.get("last_failure"),
            "is_healthy": entry.get("consecutive_failures", 0) < 3,
        }

    def get_all_health(self) -> dict[str, dict]:
        return {sid: self.get_health(sid) for sid in self.data}

    def is_source_healthy(self, source_id: str) -> bool:
        return self.get_health(source_id)["is_healthy"]
