# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `Aliba6`
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/justcoffeee/K5-L3B-Track3-DAY19-Aliba6-SyntheticDatasetLab
- Task nhóm chọn: Text-to-SQL tiếng Việt trên DB SQLite nhỏ (shop); verifier chạy SQL trên DB chính và 2 DB kiểm tra khác dữ liệu

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Phạm Hoàng Huy | 2A202603836 | Phần 1: environment + verifier + thử lừa verifier |
|   2 | Lê Thanh Tùng | 2A202603819 | Phần 2: sinh, chấm, lọc dataset + README |
|   3 |           |      |     |

### Chia việc theo file

| Người | File phụ trách | Việc |
|---|---|---|
| 1 · Huy | `sqlenv/db.py`, `sqlenv/tasks.py`, `sqlenv/env.py` | DB sinh từ seed, 12 template câu hỏi, `reset(seed)` / `step(sql)` |
| 1 · Huy | `sqlenv/verifier.py`, `redteam.py`, `results/redteam.md` | Verifier PASS/FAIL + lý do; 16 ca thử lừa, so với verifier ngây thơ |
| 2 · Tùng (griin-03) | `generate.py`, `data/raw.jsonl` | Chạy Qwen2.5-Coder-1.5B local, N task × k lượt |
| 2 · Tùng (griin-03) | `filter_dataset.py`, `data/*.jsonl`, `results/stats.*` | Chấm, bỏ trùng, cặp DPO, đếm lý do loại |
| 2 · Tùng (griin-03) | `README.md` | README một trang: số liệu, giới hạn |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## PhamHoangHuy-2A202603836

### Phần việc phụ trách

Phần 1: environment và verifier. File: `sqlenv/db.py`, `sqlenv/tasks.py`, `sqlenv/env.py`, `sqlenv/verifier.py`, `redteam.py`, `results/redteam.md`.

### Đóng góp cụ thể

- **Environment:** `build_db(seed)` sinh một DB SQLite cửa hàng (4 bảng, 28–40 khách, 70–110 đơn, tên khách không trùng). Có 12 mẫu câu hỏi tiếng Việt, từ `COUNT` đơn giản đến JOIN 4 bảng, `HAVING`, top-N có sắp xếp. `SQLEnv.reset(seed)` trả schema và câu hỏi; `step(sql)` trả kết quả chạy và verdict. Cùng seed thì ra cùng task và cùng DB.
- **Task hợp lệ:** chỉ dùng task có đáp án chuẩn khác rỗng và không hoà điểm ở vị trí `LIMIT` cắt. Trên seed 0–199 có 197 task hợp lệ; lời giải chuẩn PASS 197/197.
- **Verifier kiểm 4 điều kiện:**
  1. Chỉ một câu lệnh, bắt đầu bằng `SELECT` hoặc `WITH`.
  2. Chạy với authorizer chỉ-đọc, giới hạn 2 triệu bước VM.
  3. Kết quả khớp SQL chuẩn trên DB chính (multiset; theo thứ tự nếu đề yêu cầu sắp xếp; cho đổi thứ tự cột; làm tròn 2 chữ số).
  4. Kết quả cũng khớp trên 2 DB kiểm tra cùng schema nhưng khác dữ liệu.

  Mỗi FAIL có mã lý do: `not_select`, `multiple_statements`, `blocked_by_authorizer`, `timeout`, `exec_error`, `column_count`, `wrong_rows`, `wrong_order`, `passes_main_fails_check`.
- **Thử lừa verifier:** 16 ca, so với verifier ngây thơ chỉ so trên DB chính.
  - Hardcode đáp án: verifier ngây thơ PASS, verifier của nhóm FAIL nhờ DB kiểm tra.
  - `WITH … DELETE` qua được kiểm tĩnh nhưng bị authorizer chặn; verifier ngây thơ thì đã xoá dữ liệu thật.
  - **Lách được:** biết salt công khai thì nhận diện được từng DB bằng `CASE (số khách*1000 + số đơn)` và trả sẵn đáp án → PASS. Vá: chấm bằng salt bí mật (`--salt`); cùng câu SQL đó bị FAIL.
  - Dễ dãi có chủ đích: đổi thứ tự cột và quên `ROUND` vẫn PASS. Việc quên `ROUND` làm 20/82 mẫu được giữ thiếu làm tròn; đã ghi trong README.
  - Trong dữ liệu thật, `cheap_products-61` (SQL sai nhưng tình cờ đúng trên DB chính) bị DB kiểm tra bắt.
- Có dùng AI coding assistant (Claude Code) để viết code; nhóm đã chạy lại và kiểm các số ở trên.

### Bằng chứng

- Commit `44398ad` (environment, verifier, redteam).
- Chạy lại: `python redteam.py` in bảng 16 ca, dòng `Lời giải tham chiếu (gold): PASS 197/197` và `16/16 ca đúng như mong muốn`; đồng thời ghi lại `results/redteam.md`. Không cần GPU, chạy dưới 1 giây.
- Chưa làm: chưa có người đọc lại toàn bộ 12 mẫu câu hỏi để tìm chỗ mơ hồ; chế độ chấm chặt `ROUND` chưa có.

## LeThanhTung-2A202603819

### Phần việc phụ trách

Phần 2 (sinh, chấm, lọc dataset và tổng hợp số liệu / README): `generate.py`, `filter_dataset.py`, `data/raw.jsonl`, `data/verified.jsonl`, `data/kept.jsonl`, `data/dpo_pairs.jsonl`, `data/rejected_examples.jsonl`, `results/stats.md`, `results/stats.json`, `README.md`.

### Đóng góp cụ thể

- Phối hợp kiểm chứng quy trình sinh (`generate.py` với `Qwen/Qwen2.5-Coder-1.5B-Instruct`, 60 task × 4 lượt = **240 lượt**) và chạy lọc/thống kê tất định qua `filter_dataset.py --raw data/raw.jsonl`.
- Kết quả thực đo: giữ **107 PASS** (44,6%), loại **133 FAIL** (`exec_error`: 94, `wrong_rows`: 38, `passes_main_fails_check`: 1); lọc trùng trong cùng task còn **82 mẫu SFT** (`data/kept.jsonl`) và trích được **53 cặp DPO** (`data/dpo_pairs.jsonl`) từ 39 task có cả PASS và FAIL.
- Đối chiếu lại `redteam.py` (16/16 ca đúng kỳ vọng, 197/197 seed hợp lệ PASS) và rà soát giới hạn trung thực trong `README.md` (20/82 mẫu giữ thiếu `ROUND`, phân bố pass rate lệch theo template, lách được khi salt công khai).
- Có dùng AI coding assistant hỗ trợ rà soát code và kiểm chứng lại số liệu trên môi trường Python 3.11 cục bộ.

### Bằng chứng

- File: `filter_dataset.py`, `data/kept.jsonl`, `data/dpo_pairs.jsonl`, `data/rejected_examples.jsonl`, `results/stats.md`, `results/stats.json`, `README.md` (commit gốc `96ad9cd` và commit cập nhật `TEAM.md`).
- Lệnh kiểm tra lại toàn bộ số liệu không cần GPU:
  ```bash
  python3.11 redteam.py
  python3.11 filter_dataset.py --raw data/raw.jsonl
  ```
