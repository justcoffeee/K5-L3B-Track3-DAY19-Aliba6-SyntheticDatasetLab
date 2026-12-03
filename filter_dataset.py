"""Phần 2b: chấm mọi output thô bằng verifier, lọc, và đếm.

Chạy:  python filter_dataset.py --raw data/raw.jsonl
Ghi:
  data/verified.jsonl          mọi lượt + verdict + lý do
  data/kept.jsonl              lượt PASS, bỏ trùng câu SQL trong cùng task  (dataset SFT)
  data/dpo_pairs.jsonl         cặp (PASS, FAIL) cùng task                  (dataset DPO)
  data/rejected_examples.jsonl tối đa 3 mẫu bị loại cho mỗi lý do
  results/stats.json, results/stats.md
Không gọi model, chạy lại cho cùng số.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from sqlenv.tasks import make_task
from sqlenv.verifier import DEFAULT_SALT, check_db_seeds, verify

ROOT = Path(__file__).parent


def norm_sql(sql: str) -> str:
    return re.sub(r"\s+", " ", sql.strip().lower())


def dump(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw.jsonl")
    ap.add_argument("--salt", default=DEFAULT_SALT)
    args = ap.parse_args()

    raw = [json.loads(l) for l in Path(args.raw).read_text(encoding="utf-8").splitlines() if l.strip()]
    seeds_cache: dict[str, list[int]] = {}
    verified = []
    for r in raw:
        task = make_task(r["seed"])
        if task.task_id not in seeds_cache:
            seeds_cache[task.task_id] = check_db_seeds(task, args.salt)
        v = verify(task, r["seed"], r["sql"], check_seeds=seeds_cache[task.task_id])
        verified.append({**r, "verdict": v.label, "reason": v.reason, "detail": v.detail,
                         "gold_sql": task.gold_sql})

    by_task: dict[str, list[dict]] = defaultdict(list)
    for r in verified:
        by_task[r["task_id"]].append(r)

    kept, dup_dropped, pairs = [], 0, []
    for tid, rows in by_task.items():
        seen = set()
        passes = [r for r in rows if r["verdict"] == "PASS"]
        fails = [r for r in rows if r["verdict"] == "FAIL"]
        for r in passes:
            key = norm_sql(r["sql"])
            if key in seen:
                dup_dropped += 1
                continue
            seen.add(key)
            kept.append({"task_id": tid, "question": r["question"], "sql": r["sql"],
                         "template": r["template"], "sample": r["sample"]})
        for p, n in zip(passes, fails):
            pairs.append({"task_id": tid, "question": p["question"], "chosen": p["sql"],
                          "rejected": n["sql"], "rejected_reason": n["reason"]})

    reasons = Counter(r["reason"] for r in verified if r["verdict"] == "FAIL")
    examples, per_reason = [], Counter()
    for r in verified:
        if r["verdict"] == "FAIL" and per_reason[r["reason"]] < 3:
            per_reason[r["reason"]] += 1
            examples.append({k: r[k] for k in ("task_id", "question", "sql", "reason", "detail", "gold_sql")})

    tmpl = defaultdict(lambda: [0, 0])
    for r in verified:
        tmpl[r["template"]][0] += r["verdict"] == "PASS"
        tmpl[r["template"]][1] += 1
    task_kind = Counter()
    for rows in by_task.values():
        n_pass = sum(r["verdict"] == "PASS" for r in rows)
        task_kind["all_pass" if n_pass == len(rows) else "all_fail" if n_pass == 0 else "mixed"] += 1

    n_pass = sum(r["verdict"] == "PASS" for r in verified)
    stats = {
        "raw_file": args.raw, "salt": args.salt,
        "model": raw[0]["model"] if raw else None,
        "n_tasks": len(by_task), "k_per_task": len(raw) // max(len(by_task), 1),
        "n_generated": len(verified), "n_pass": n_pass, "n_fail": len(verified) - n_pass,
        "pass_rate": round(n_pass / max(len(verified), 1), 4),
        "n_kept_after_dedup": len(kept), "n_duplicate_pass_dropped": dup_dropped,
        "n_dpo_pairs": len(pairs),
        "fail_reasons": dict(reasons.most_common()),
        "tasks": dict(task_kind),
        "per_template": {k: {"pass": v[0], "total": v[1], "rate": round(v[0] / v[1], 3)}
                         for k, v in sorted(tmpl.items())},
    }

    dump(ROOT / "data" / "verified.jsonl", verified)
    dump(ROOT / "data" / "kept.jsonl", kept)
    dump(ROOT / "data" / "dpo_pairs.jsonl", pairs)
    dump(ROOT / "data" / "rejected_examples.jsonl", examples)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [f"# Số liệu dataset\n\nSinh bởi `python filter_dataset.py --raw {args.raw}`.\n",
          f"- Model: `{stats['model']}`",
          f"- Task: {stats['n_tasks']} × {stats['k_per_task']} lượt = **{stats['n_generated']} lượt sinh**",
          f"- PASS: **{n_pass}** ({stats['pass_rate']:.1%}), FAIL: {stats['n_fail']}",
          f"- Giữ sau khi bỏ SQL trùng trong cùng task: **{len(kept)}** (bỏ {dup_dropped} bản trùng)",
          f"- Cặp DPO (PASS, FAIL cùng task): {len(pairs)}",
          f"- Task toàn PASS / có cả hai / toàn FAIL: {task_kind['all_pass']} / {task_kind['mixed']} / {task_kind['all_fail']}",
          "\n## Lý do bị loại\n", "| Lý do | Số lượt |", "|---|--:|"]
    md += [f"| `{k}` | {v} |" for k, v in reasons.most_common()]
    md += ["\n## Theo template\n", "| Template | PASS / tổng | Tỉ lệ |", "|---|--:|--:|"]
    md += [f"| {k} | {v['pass']} / {v['total']} | {v['rate']:.0%} |" for k, v in stats["per_template"].items()]
    (ROOT / "results" / "stats.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
