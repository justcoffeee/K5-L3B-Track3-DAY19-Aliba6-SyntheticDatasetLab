"""Environment một bước: reset(seed) -> đề bài; step(sql) -> kết quả chạy + verdict."""
from __future__ import annotations

import sqlite3

from .db import SCHEMA, build_db
from .tasks import Task, make_task
from .verifier import Verdict, is_unambiguous, main_db_seed, run_sql, verify


class SQLEnv:
    def __init__(self) -> None:
        self.task: Task | None = None
        self.seed: int | None = None
        self.trajectory: list[dict] = []

    def reset(self, seed: int) -> dict:
        self.seed = seed
        self.task = make_task(seed)
        self.trajectory = []
        return {"task_id": self.task.task_id, "schema": SCHEMA, "question": self.task.question}

    def step(self, sql: str) -> tuple[dict, Verdict]:
        assert self.task is not None and self.seed is not None, "gọi reset() trước"
        conn = build_db(main_db_seed(self.seed))
        try:
            preview = {"rows": run_sql(conn, sql)[:10]}
        except (sqlite3.Error, Exception) as e:  # noqa: BLE001
            preview = {"error": str(e)}
        verdict = verify(self.task, self.seed, sql)
        self.trajectory.append({"action": sql, "observation": preview, "verdict": verdict.label})
        return preview, verdict


def valid_seed(seed: int) -> bool:
    """Task chỉ dùng nếu đáp án chuẩn trên DB chính rõ ràng (khác rỗng, không hoà)."""
    return is_unambiguous(build_db(main_db_seed(seed)), make_task(seed))
