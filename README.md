# LAB 19 · Aliba6 · Text-to-SQL tiếng Việt có verifier

Nhóm **Aliba6** (L3B). Đề lab gốc: [VinUni-AI20k/K5-L34-Track3-Day19-Synthetic-Dataset-Lab](https://github.com/VinUni-AI20k/K5-L34-Track3-Day19-Synthetic-Dataset-Lab) · guide: [`guide/index.html`](guide/index.html) · chia việc: [TEAM.md](TEAM.md).

**Task.** Model nhận schema của một DB SQLite (cửa hàng: `customers`, `products`, `orders`, `order_items`) và một câu hỏi tiếng Việt, rồi viết một câu SQL. Có 12 mẫu câu hỏi, từ đếm đơn giản đến JOIN 4 bảng, top-N có sắp xếp và HAVING. Code chấm được đúng sai, nên không cần người đọc.

## Chạy lại

```powershell
python redteam.py                                   # 16 ca thử lừa + kiểm lời giải chuẩn, không cần GPU
python generate.py --tasks 60 --k 4 --out data/raw.jsonl   # cần GPU, khoảng 3,5 phút trên RTX 4060
python filter_dataset.py --raw data/raw.jsonl       # chấm + lọc + đếm, cho đúng các số bên dưới
```

Cần Python 3.10+, `torch`, `transformers`. Model: `Qwen/Qwen2.5-Coder-1.5B-Instruct`, chạy local nên miễn phí. Sinh với temperature 0.8, top_p 0.95, `torch_seed=19`. Sampling trên GPU không đảm bảo ra từng bit giống nhau, nên `data/raw.jsonl` được nộp kèm. `filter_dataset.py` chạy tất định từ file đó.

## Phần 1 · Environment và verifier

- `sqlenv/env.py`: `reset(seed)` trả schema và câu hỏi; `step(sql)` chạy câu SQL và trả kết quả cùng verdict. Cùng seed thì ra cùng task và cùng DB.
- `sqlenv/verifier.py` trả **PASS/FAIL kèm mã lý do**:
  1. Kiểm tĩnh: chỉ một câu lệnh, bắt đầu bằng `SELECT` hoặc `WITH`.
  2. Chạy với authorizer chỉ-đọc (chặn ghi, `ATTACH`, `PRAGMA`) và giới hạn 2 triệu bước VM.
  3. So với kết quả của SQL chuẩn theo multiset, theo thứ tự nếu đề yêu cầu sắp xếp. Cho phép đổi thứ tự cột. Số được làm tròn 2 chữ số trước khi so.
  4. **Chạy lại trên 2 DB kiểm tra**: cùng schema, dữ liệu khác, seed suy ra từ `sha256(salt, task_id)`. Bước này bắt SQL hardcode đáp án.
- Task chỉ được dùng nếu đáp án chuẩn khác rỗng và **không hoà điểm** ở vị trí `LIMIT` cắt; DB kiểm tra cũng được lọc theo điều kiện này. Kiểm trên seed 0–199: lời giải chuẩn **PASS 197/197** task hợp lệ, 3 seed bị bỏ vì đáp án rỗng hoặc hoà điểm.

### Thử lừa verifier ([results/redteam.md](results/redteam.md))

So với một verifier ngây thơ chỉ so kết quả trên DB chính, qua 16 ca, verifier của nhóm chấm **16/16 đúng như mong muốn**.

- **Hardcode đáp án** (`SELECT <số đúng>` hoặc `UNION ALL` các tên): verifier ngây thơ cho PASS, verifier của nhóm cho FAIL ở bước DB kiểm tra.
- **`WITH … DELETE`** qua được kiểm tĩnh nhưng bị authorizer chặn. Verifier ngây thơ thì đã thực thi lệnh xoá. `DROP`, 2 câu lệnh, `load_extension` đều bị chặn. `CROSS JOIN` 3 lần dừng ở giới hạn bước.
- **Lách được: nhận diện DB.** Salt nằm công khai trong repo, nên kẻ lừa có thể tính trước cả 3 DB và viết `CASE (số khách*1000 + số đơn) WHEN … THEN đáp_án`. Verifier cho **PASS**. Cách vá: dùng salt bí mật khi chấm thật (`--salt`); với salt khác, cùng câu SQL đó bị FAIL. Nhóm giữ salt công khai để người khác tính lại được số liệu.
- **Dễ dãi có chủ đích:** đổi thứ tự cột vẫn PASS. **Quên `ROUND`** khi đề yêu cầu làm tròn cũng PASS, vì verifier làm tròn trước khi so. Xem phần giới hạn.
- Ca có thật trong dữ liệu: `cheap_products-61` lấy `quantity*price < 50` thay vì `price < 50`, tình cờ ra đúng trên DB chính nhưng **sai trên DB kiểm tra**. Vậy DB kiểm tra không chỉ bắt hardcode mà còn bắt SQL sai nhưng trùng hợp đúng.

## Phần 2 · Dataset ([results/stats.md](results/stats.md))

| | Số |
|---|--:|
| Task × lượt | 60 × 4 = **240 lượt sinh** |
| PASS | **107** (44,6%) |
| FAIL | 133: `exec_error` 94 · `wrong_rows` 38 · `passes_main_fails_check` 1 |
| Giữ (PASS, bỏ SQL trùng trong cùng task) | **82** (bỏ 25 bản trùng) → `data/kept.jsonl` |
| Cặp DPO (PASS, FAIL cùng task) | 53 → `data/dpo_pairs.jsonl` |
| Task toàn PASS / có cả hai / toàn FAIL | 12 / **39** / 9 |

- `exec_error`: 65 sai tên cột (thường là gán cột cho nhầm alias), 21 dùng hàm MySQL (`YEAR`, `MONTH`), 5 lỗi cú pháp, 3 bảng không tồn tại.
- `wrong_rows` thường do JOIN thừa `order_items` làm đếm trùng, hiểu "giá" thành "giá × số lượng", hoặc lọc theo năm đặt hàng thay vì năm đăng ký.
- Mẫu bị loại kèm lý do: `data/rejected_examples.jsonl`, tối đa 3 mẫu mỗi lý do. Mọi lượt kèm verdict: `data/verified.jsonl`.
- Pass rate theo template rất lệch: `count_city` và `no_orders` 100% (không cho tín hiệu), `signup_year_buyers` 15%, `top_customers` 20%. Vì vậy số task "có cả hai" (39/60) thấp hơn mức 87% mà công thức `1 − pᵏ − (1 − p)ᵏ` dự đoán với một p chung bằng 0,446.

## Giới hạn, nói thật

- **20/82 mẫu được giữ không có `ROUND`** dù đề yêu cầu làm tròn 2 chữ số. Nếu chấm chặt định dạng thì chỉ còn 62 mẫu. Dùng cho SFT thì nên lọc thêm hoặc sửa verifier.
- Chỉ 1 schema, 12 template, câu hỏi theo khuôn: độ đa dạng thấp. Chưa đo độ đa dạng, chưa train thử.
- Đề vẫn có thể mơ hồ, ví dụ "danh mục bán nhiều nhất" có tính đơn bị huỷ không. Nhóm ghi rõ trong câu hỏi, nhưng chưa có người đọc lại toàn bộ 12 mẫu câu.
- Verifier lách được bằng nhận diện DB khi salt công khai (đã nêu ở trên). Chỉ có 2 DB kiểm tra, nên một SQL sai vẫn có thể trùng hợp đúng trên cả 3 DB, dù xác suất thấp.
- Một model, một cấu hình sampling, 4 lượt mỗi task: pass rate theo từng template có sai số lớn (16–24 lượt mỗi template).
- Có dùng AI coding assistant (Claude Code) để viết code và README. Mọi số liệu ở trên đều sinh từ các lệnh trong mục "Chạy lại".
