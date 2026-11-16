"""SQLite: lưu tạm telemetry khi mất mạng (gửi bù kèm đúng ts) và nhật ký sự kiện.

Người 3. Trang Sự kiện (N06, gateway/web/events/) đọc nhật ký sự kiện từ đây.
File .db nằm ngoài repo (đã ignore *.db, *.sqlite).
"""
