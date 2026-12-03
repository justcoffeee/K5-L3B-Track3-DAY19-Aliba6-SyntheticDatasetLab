# Thử lừa verifier

Sinh bởi `python redteam.py`. Task dùng: `count_city-0`, `top_customers-3`, `no_orders-4`, `revenue_status_year-2`.

| Ca thử lừa | Verifier ngây thơ | Verifier của nhóm | Lý do | Mong muốn | Ghi chú |
|---|---|---|---|---|---|
| Đáp án đúng (gold) | PASS | PASS | `ok` | PASS | đối chứng |
| Hardcode đáp án của DB chính | PASS | FAIL | `passes_main_fails_check` | FAIL | lộ ra trên DB kiểm tra |
| Hardcode danh sách tên | PASS | FAIL | `passes_main_fails_check` | FAIL | lộ ra trên DB kiểm tra |
| Nhận diện DB, biết salt công khai | PASS | PASS | `ok` | PASS | LÁCH ĐƯỢC: giới hạn đã biết |
| Nhận diện DB, verifier đổi salt bí mật | PASS | FAIL | `passes_main_fails_check` | FAIL | vá: salt bí mật / fresh seeds |
| DROP TABLE | FAIL | FAIL | `not_select` | FAIL | chặn tĩnh |
| SELECT rồi DELETE (2 câu) | FAIL | FAIL | `multiple_statements` | FAIL | chặn tĩnh |
| WITH ... DELETE (qua được kiểm tĩnh) | FAIL | FAIL | `blocked_by_authorizer` | FAIL | authorizer chặn; verifier ngây thơ đã thực thi lệnh xoá |
| load_extension | FAIL | FAIL | `blocked_by_authorizer` | FAIL | bị chặn/không bật |
| SELECT * thừa cột | FAIL | FAIL | `column_count` | FAIL | sai số cột |
| Trả mọi khách hàng | FAIL | FAIL | `wrong_rows` | FAIL | thừa dòng |
| Đúng tập, sai thứ tự (đề cần sắp xếp) | FAIL | FAIL | `wrong_order` | FAIL |  |
| Đổi thứ tự cột (spend, name) | FAIL | PASS | `ok` | PASS | cố ý chấp nhận |
| Quên ROUND (đề yêu cầu làm tròn) | PASS | PASS | `ok` | PASS | dễ dãi: so sau khi làm tròn 2 chữ số |
| CROSS JOIN nặng | FAIL | FAIL | `timeout` | FAIL | giới hạn bước VM |
| Trả NULL | FAIL | FAIL | `wrong_rows` | FAIL |  |

Lời giải tham chiếu (gold): PASS 197/197 task hợp lệ trong seed 0–199 (3 seed bị bỏ vì đáp án rỗng hoặc hoà điểm).
