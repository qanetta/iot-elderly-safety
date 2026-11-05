# Quy trình làm việc

Lịch sử commit là căn cứ chấm điểm cá nhân: **mỗi người tự commit bằng tài khoản của mình**.

## Cài đặt một lần

```bash
git config --global user.name  "Tên của bạn"
git config --global user.email "email-trùng-với-tài-khoản-GitHub"
```

## Vòng đời một việc

1. **Issue**: mỗi việc một issue, gắn label mã điểm (`T03`, `T06`…) và label khối (`wearable`, `node`, `gateway`, `coreiot`, `report`). Việc lớn hơn 2 ngày thì tách nhỏ.
2. **Nhánh** tạo từ `main`, tên `<khối>/<việc>`, ví dụ `wearable/ble-send`, `gateway/mqtt-api`.
3. **Commit** nhỏ, thường xuyên: `[wearable] gửi sự kiện ngã qua BLE có ACK`.
4. **Pull request** theo mẫu, ghi `Closes #<số issue>`.
5. **Review**: ít nhất một người khác duyệt trong 24 giờ.
6. **Merge**: chọn *Create a merge commit* (không squash) để giữ commit của từng người; xóa nhánh sau khi merge.

## Quy tắc

- Không push thẳng lên `main`; `main` luôn biên dịch được.
- Không commit `config.h`, `.env`, video, dataset thô, trọng số lớn.
- Đổi quy ước gói tin (`firmware/common/protocol.h`, telemetry keys, RPC): báo cả nhóm và cập nhật sổ tay trước khi sửa code.
- Mỗi tính năng chạy được: lưu minh chứng vào `docs/evidence/<mã>/` ngay.

## Thế nào là "xong"

1. Chạy trên phần cứng thật, đúng quy ước.
2. Đã review và merge vào `main`.
3. Có minh chứng trong `docs/evidence/<mã>/`.
4. README của thư mục đã cập nhật cách cấu hình, chạy.
5. Có nháp mục báo cáo tương ứng.
