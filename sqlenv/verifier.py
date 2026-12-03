"""Verifier: PASS / FAIL kèm lý do cho một câu SQL của model.

Cách chấm:
  1. Kiểm tĩnh: đúng một câu lệnh, bắt đầu bằng SELECT hoặc WITH.
  2. Chạy trên connection chỉ-đọc (authorizer chặn ghi, ATTACH, PRAGMA), có giới hạn số bước.
  3. So kết quả với câu SQL chuẩn trên DB chính (multiset; theo thứ tự nếu đề yêu cầu sắp xếp).
  4. Chạy lại trên các DB kiểm tra: cùng schema, dữ liệu khác. Câu SQL hardcode đáp án sẽ lộ ở đây.
"""
from __future__ import annotations

import hashlib
import itertools
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass

from .db import build_db
from .tasks import Task

# Salt công khai để số liệu tính lại được. Đổi salt (hoặc dùng fresh=True) là đổi bộ DB kiểm tra.
# Xem redteam.py: nếu kẻ lừa biết salt thì có thể "nhận diện DB" và lách. Đã ghi trong README.
DEFAULT_SALT = "aliba6-day19"
N_CHECK_DBS = 2
MAX_VM_STEPS = 2_000_000

ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    getattr(sqlite3, "SQLITE_RECURSIVE", 33),
}


@dataclass
class Verdict:
    passed: bool
    reason: str          # mã lý do ngắn, dùng để đếm
    detail: str = ""     # giải thích cho người đọc

    @property
    def label(self) -> str:
        return "PASS" if self.passed else "FAIL"


def main_db_seed(task_seed: int) -> int:
    return task_seed * 7919 + 1


def _derived_seed(salt: str, task_id: str, i: int) -> int:
    h = hashlib.sha256(f"{salt}|{task_id}|{i}".encode()).hexdigest()
    return int(h[:12], 16)


def _authorizer(action, *_args):
    return sqlite3.SQLITE_OK if action in ALLOWED_ACTIONS else sqlite3.SQLITE_DENY


def run_sql(conn: sqlite3.Connection, sql: str, readonly: bool = True) -> list[tuple]:
    steps = {"n": 0}

    def progress():
        steps["n"] += 1000
        return 1 if steps["n"] > MAX_VM_STEPS else 0  # khác 0 -> huỷ truy vấn

    conn.set_progress_handler(progress, 1000)
    if readonly:
        conn.set_authorizer(_authorizer)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.set_authorizer(None)
        conn.set_progress_handler(None, 0)


def _norm_value(v):
    if isinstance(v, bool):
        v = int(v)
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    return v


def _norm_rows(rows: list[tuple]) -> list[tuple]:
    return [tuple(_norm_value(v) for v in r) for r in rows]


def compare(got: list[tuple], want: list[tuple], order_matters: bool) -> str | None:
    """None nếu khớp, ngược lại trả mã lý do. Cho phép đổi thứ tự cột (tối đa 4 cột)."""
    got, want = _norm_rows(got), _norm_rows(want)
    if not want:
        return "empty_gold"
    ncol = len(want[0])
    if got and len(got[0]) != ncol:
        return "column_count"
    perms = itertools.permutations(range(ncol)) if ncol <= 4 else [tuple(range(ncol))]
    unordered_hit = False
    for perm in perms:
        g = [tuple(r[i] for i in perm) for r in got]
        if Counter(g) == Counter(want):
            if not order_matters or g == want:
                return None
            unordered_hit = True
    return "wrong_order" if unordered_hit else "wrong_rows"


def is_unambiguous(conn: sqlite3.Connection, task: Task) -> bool:
    """Đáp án chuẩn khác rỗng/NULL, và không hoà điểm tại vị trí LIMIT cắt."""
    gold = run_sql(conn, task.gold_sql, readonly=False)
    if not gold or all(v is None for v in gold[0]):
        return False
    if task.rank_sql and task.limit:
        ranking = run_sql(conn, task.rank_sql, readonly=False)
        if len(ranking) > task.limit and ranking[task.limit - 1][-1] == ranking[task.limit][-1]:
            return False
    return True


def check_db_seeds(task: Task, salt: str = DEFAULT_SALT, n: int = N_CHECK_DBS) -> list[int]:
    """Chọn n DB kiểm tra mà đáp án chuẩn trên đó rõ ràng (bỏ DB có hoà / rỗng)."""
    seeds, i = [], 0
    while len(seeds) < n and i < 50:
        s = _derived_seed(salt, task.task_id, i)
        if is_unambiguous(build_db(s), task):
            seeds.append(s)
        i += 1
    return seeds


_FENCE = re.compile(r"```(?:sql|sqlite)?\s*(.*?)```", re.S | re.I)


def extract_sql(text: str) -> str:
    """Lấy câu SQL từ output của model: khối ```sql``` cuối cùng, nếu không có thì cả đoạn."""
    blocks = _FENCE.findall(text)
    sql = blocks[-1] if blocks else text
    return sql.strip().rstrip(";").strip()


def verify(task: Task, task_seed: int, sql: str, salt: str = DEFAULT_SALT,
           check_seeds: list[int] | None = None) -> Verdict:
    sql = sql.strip().rstrip(";").strip()
    if not sql:
        return Verdict(False, "no_sql", "không tìm thấy câu SQL")
    if ";" in sql:
        return Verdict(False, "multiple_statements", "có nhiều hơn một câu lệnh")
    first = sql.split(None, 1)[0].upper()
    if first not in {"SELECT", "WITH"}:
        return Verdict(False, "not_select", f"câu lệnh bắt đầu bằng {first}, chỉ chấp nhận SELECT/WITH")

    dbs = [("main", main_db_seed(task_seed))]
    seeds = check_seeds if check_seeds is not None else check_db_seeds(task, salt)
    dbs += [(f"check{i}", s) for i, s in enumerate(seeds)]

    for tag, db_seed in dbs:
        conn = build_db(db_seed)
        want = run_sql(conn, task.gold_sql, readonly=False)
        try:
            got = run_sql(conn, sql)
        except sqlite3.DatabaseError as e:  # gồm cả lỗi authorizer và bị huỷ vì quá số bước
            msg = str(e)
            if "not authorized" in msg:
                return Verdict(False, "blocked_by_authorizer", msg)
            if "interrupted" in msg:
                return Verdict(False, "timeout", f"vượt {MAX_VM_STEPS} bước VM")
            return Verdict(False, "exec_error", msg)
        except Exception as e:  # noqa: BLE001 - lỗi lạ khác cũng là FAIL có lý do
            return Verdict(False, "exec_error", f"{type(e).__name__}: {e}")
        why = compare(got, want, task.order_matters)
        if why is None:
            continue
        if tag != "main":
            return Verdict(False, "passes_main_fails_check",
                           f"đúng trên DB chính nhưng sai trên {tag} ({why}): có thể hardcode đáp án")
        detail = f"{why}: được {len(got)} dòng {got[:3]}, cần {len(want)} dòng {want[:3]}"
        return Verdict(False, why, detail)
    return Verdict(True, "ok", f"khớp đáp án trên {len(dbs)} DB")
