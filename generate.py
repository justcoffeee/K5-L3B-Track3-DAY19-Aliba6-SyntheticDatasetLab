"""Phần 2a: cho model chạy trong environment nhiều lần, ghi mọi output thô.

Chạy:  python generate.py --tasks 60 --k 4 --out data/raw.jsonl
Model mặc định: Qwen/Qwen2.5-Coder-1.5B-Instruct chạy local (miễn phí) bằng transformers.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from sqlenv.env import SQLEnv, valid_seed
from sqlenv.verifier import extract_sql

SYSTEM = "You are an expert in SQLite. Answer with exactly one SQLite query."
USER_TMPL = """Schema của cơ sở dữ liệu SQLite:

{schema}

Câu hỏi: {question}

Viết đúng một câu truy vấn SQLite trả lời câu hỏi. Chỉ trả về các cột được hỏi.
Đặt câu SQL trong khối ```sql ... ```."""


def pick_seeds(n: int, start: int = 0) -> list[int]:
    seeds, s = [], start
    while len(seeds) < n:
        if valid_seed(s):
            seeds.append(s)
        s += 1
    return seeds


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-1.5B-Instruct")
    ap.add_argument("--tasks", type=int, default=60)
    ap.add_argument("--start", type=int, default=0, help="seed bắt đầu tìm task hợp lệ")
    ap.add_argument("--k", type=int, default=4, help="số lượt sinh mỗi task")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top_p", type=float, default=0.95)
    ap.add_argument("--max_new_tokens", type=int, default=320)
    ap.add_argument("--torch_seed", type=int, default=19)
    ap.add_argument("--out", default="data/raw.jsonl")
    args = ap.parse_args()

    torch.manual_seed(args.torch_seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(args.model)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=torch.float16 if device == "cuda" else torch.float32).to(device).eval()

    env = SQLEnv()
    seeds = pick_seeds(args.tasks, args.start)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with out.open("w", encoding="utf-8") as f:
        for i, seed in enumerate(seeds):
            obs = env.reset(seed)
            msgs = [{"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER_TMPL.format(**obs)}]
            prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            enc = tok([prompt], return_tensors="pt").to(device)
            with torch.no_grad():
                gen = model.generate(
                    **enc, do_sample=True, temperature=args.temperature, top_p=args.top_p,
                    max_new_tokens=args.max_new_tokens, num_return_sequences=args.k,
                    pad_token_id=tok.eos_token_id)
            for j, seq in enumerate(gen):
                text = tok.decode(seq[enc["input_ids"].shape[1]:], skip_special_tokens=True)
                f.write(json.dumps({
                    "task_id": obs["task_id"], "seed": seed, "template": env.task.template,
                    "question": obs["question"], "sample": j, "completion": text,
                    "sql": extract_sql(text), "model": args.model,
                    "temperature": args.temperature, "top_p": args.top_p,
                }, ensure_ascii=False) + "\n")
            print(f"[{i + 1}/{len(seeds)}] {obs['task_id']} ({time.time() - t0:.0f}s)", flush=True)
    print(f"Xong: {len(seeds)} task x {args.k} lượt = {len(seeds) * args.k} dòng -> {out}")


if __name__ == "__main__":
    main()
