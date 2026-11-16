"""Giao tiếp USB serial với Bridge (YoloUNO #1).

Người 3 (CV25).
- Đọc từng dòng: dòng bắt đầu bằng '#' là log, bỏ qua; còn lại là JSON, ví dụ
  {"type":"room","node_id":"R01","seq":42,"buzzer":0,"ok_pressed":0}
- Ghi lệnh xuống Bridge, mỗi lệnh một dòng JSON kết thúc bằng '\n', ví dụ
  {"to":"R01","method":"setBuzzer","params":true}

Hàm dự kiến (ghi lại trong gateway/README.md khi chốt):
    read_packets() -> Iterator[dict]
    send_command(to: str, method: str, params) -> None
"""
