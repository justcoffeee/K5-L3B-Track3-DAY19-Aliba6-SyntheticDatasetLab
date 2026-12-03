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
|   2 | _(griin-03 điền)_ | _(điền)_ | Phần 2: sinh, chấm, lọc dataset + README |
|   3 |           |      |     |

### Chia việc theo file

| Người | File phụ trách | Việc |
|---|---|---|
| 1 · Huy | `sqlenv/db.py`, `sqlenv/tasks.py`, `sqlenv/env.py` | DB sinh từ seed, 12 template câu hỏi, `reset(seed)` / `step(sql)` |
| 1 · Huy | `sqlenv/verifier.py`, `redteam.py`, `results/redteam.md` | Verifier PASS/FAIL + lý do; 16 ca thử lừa, so với verifier ngây thơ |
| 2 · griin-03 | `generate.py`, `data/raw.jsonl` | Chạy Qwen2.5-Coder-1.5B local, N task × k lượt |
| 2 · griin-03 | `filter_dataset.py`, `data/*.jsonl`, `results/stats.*` | Chấm, bỏ trùng, cặp DPO, đếm lý do loại |
| 2 · griin-03 | `README.md` | README một trang: số liệu, giới hạn |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## HoVaTen-MSSV

### Phần việc phụ trách

Phần 1 (environment, verifier) hay phần 2 (sinh, chấm, lọc), và file nào.

### Đóng góp cụ thể

Task làm gì và verifier kiểm điều kiện nào. Ca đã thử lừa: verifier chấm gì, vá thế nào nếu lách được. Nếu phụ trách dataset: sinh bao nhiêu, giữ bao nhiêu, vì sao loại. Nếu dùng AI coding assistant, ghi một dòng ở đây và trong README.

### Bằng chứng

Đường dẫn file hoặc mã commit. Một lệnh hoặc một lần chạy người khác tính lại được (số sinh, số giữ, số loại). Phần chưa chạy: ghi đúng tình trạng trong mục này và trong README.
