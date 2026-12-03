# Số liệu dataset

Sinh bởi `python filter_dataset.py --raw data/raw.jsonl`.

- Model: `Qwen/Qwen2.5-Coder-1.5B-Instruct`
- Task: 60 × 4 lượt = **240 lượt sinh**
- PASS: **107** (44.6%), FAIL: 133
- Giữ sau khi bỏ SQL trùng trong cùng task: **82** (bỏ 25 bản trùng)
- Cặp DPO (PASS, FAIL cùng task): 53
- Task toàn PASS / có cả hai / toàn FAIL: 12 / 39 / 9

## Lý do bị loại

| Lý do | Số lượt |
|---|--:|
| `exec_error` | 94 |
| `wrong_rows` | 38 |
| `passes_main_fails_check` | 1 |

## Theo template

| Template | PASS / tổng | Tỉ lệ |
|---|--:|--:|
| avg_price_cat | 11 / 20 | 55% |
| best_category_qty | 5 / 20 | 25% |
| cheap_products | 5 / 20 | 25% |
| count_city | 24 / 24 | 100% |
| month_orders | 9 / 20 | 45% |
| most_cancelled_city | 6 / 16 | 38% |
| multi_category_customers | 4 / 20 | 20% |
| no_orders | 20 / 20 | 100% |
| orders_per_city | 7 / 20 | 35% |
| revenue_status_year | 9 / 20 | 45% |
| signup_year_buyers | 3 / 20 | 15% |
| top_customers | 4 / 20 | 20% |
