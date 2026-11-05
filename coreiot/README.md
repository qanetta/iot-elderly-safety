# CoreIOT – Người 3

Lưu bản export JSON của cấu hình CoreIOT để người khác import lại được (Chương 6 của báo cáo).

| Thư mục | Nội dung | Mã điểm |
| --- | --- | --- |
| `device-profiles/` | Device profile cho Wearable, Room, Camera, Gateway | T11 |
| `dashboards/` | Dashboard người thân | T11 |
| `rulechains/` | RuleChain cảnh báo nhiều tầng | T12, T13 |

Đặt tên file: `<loại>_<tên>_v<số>.json`, ví dụ `rulechain_fall-alert_v2.json`.
Kiểm tra file export không chứa access token trước khi commit.
