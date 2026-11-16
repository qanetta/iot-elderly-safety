# Quy trình làm việc

Lịch sử commit là căn cứ chấm điểm cá nhân: **mỗi người tự commit bằng tài khoản của mình**.
Bản đầy đủ (bản đồ mã nguồn, cấu trúc thư mục, quy ước gói tin) nằm trong sổ tay nhóm.

## Cài đặt một lần

```bash
git config --global user.name  "Tên của bạn"
git config --global user.email "email-trùng-với-tài-khoản-GitHub"
```

## Mô hình nhánh

- **`main`** luôn build và chạy được, chỉ nhận code qua Pull Request (PR). Không push thẳng vào `main`.
- **Nhánh tính năng** tách từ `main` mới nhất, tên `<khối>/<việc>`. Khối là một trong:
  `wearable`, `ai`, `node`, `gateway`, `coreiot`, `docs`.
  Ví dụ: `node/esp-now-basic`, `gateway/fake-telemetry`, `wearable/mpu6050-forwarder`, `docs/readme-members`.
- Một nhánh cho một việc (một CV, hoặc vài CV liền nhau cùng khối). Merge xong thì xóa nhánh.
- **Không dùng nhánh `dev`.** Mốc ổn định đánh dấu bằng **tag** sau mỗi lần tích hợp:
  `v0.1-tich-hop-1`, `v0.2-tich-hop-2`, `v1.0-nop-bai`.

## Vòng đời một việc

```bash
git checkout main
git pull                                  # luôn lấy main mới nhất trước khi tạo nhánh
git checkout -b gateway/fake-telemetry
# ... viết code, chạy thử trên máy/phần cứng ...
git status                                # KHÔNG có .env, config.h, .venv/, *.pt, video
git add gateway/tools/fake_telemetry.py
git commit -m "[gateway] Add fake telemetry script for Wearable-W01 (CV12)"
git push -u origin gateway/fake-telemetry
```

1. **Issue** (nếu có): một việc một issue, gắn label mã điểm (`T06`, `N06`…) và label khối.
2. **Pull request** vào `main`, tiêu đề `[khối] mô tả (CVxx)`, điền theo mẫu, ghi `Closes #<issue>` nếu có.
3. **Review**: một người khác đọc trong vòng 24 giờ theo checklist bên dưới, rồi *Approve* hoặc *Request changes*.
   Cần sửa thì commit tiếp vào **cùng nhánh**.
4. **Merge** bằng *Create a merge commit* (không squash), rồi *Delete branch*. Cả nhóm chạy `git checkout main && git pull`.
5. Nhánh sống quá 2–3 ngày: cập nhật bằng `git merge main` (không rebase nhánh đã push).

## Commit

- Nhỏ, mỗi commit một ý và vẫn chạy được. Message: `[khối] mô tả ngắn (CVxx)`.
- Không commit hộ, không gộp code của người khác vào commit của mình.
- Làm thay việc của người khác: người làm thật là người commit; ghi rõ trong message và PR; báo chủ thư mục trước.
- **Không commit `upload_port` / `monitor_port`** vào `platformio.ini` (số COM mỗi máy khác nhau).
  Khi nạp: `pio run -t upload --upload-port COM9`, `pio device monitor -p COM9 -b 115200`.

## Quy tắc

- Không commit `config.h`, `.env`, token, mật khẩu, video, dataset thô, trọng số lớn (`*.pt`, `*.onnx`).
- Chỉ sửa thư mục thuộc vai của mình, trừ khi đã thống nhất.
- Đổi quy ước gói tin (`firmware/common/protocol.h`, telemetry keys, RPC): báo cả nhóm và cập nhật sổ tay **trước** khi sửa code.
- Struct gói tin lấy từ `protocol.h`, không định nghĩa lại trong từng node.
- `gateway/main.py` chỉ chứa luồng chạy thật; code giả lập để ở `gateway/tools/`, thử nghiệm ở `gateway/experiments/`.
- Web app Gateway không tải tài nguyên từ CDN; mọi file tĩnh để trong repo.
- Mỗi tính năng chạy được: lưu minh chứng vào `docs/evidence/<mã>/` ngay.

## Checklist review PR

1. **Đúng chỗ:** file nằm đúng vị trí theo bản đồ mã nguồn trong sổ tay; không sửa thư mục của người khác.
2. **Đúng quy ước:** tên thiết bị, telemetry key và đơn vị (`fall_conf` 0–1, `battery` %), định dạng Gateway API có `ts` và `values`,
   có `v1/gateway/connect`, RPC method, dòng JSON trên serial (log bắt đầu bằng `#`), struct lấy từ `protocol.h`.
3. **Không bí mật, không file lớn.**
4. **Chạy được:** firmware build được env tương ứng; PR có cách thử và log hoặc ảnh kết quả.
5. **Dễ hiểu khi vấn đáp:** code gọn, comment tiếng Việt ở chỗ quan trọng.
6. **Đủ kèm theo:** README thư mục cập nhật, minh chứng trong `docs/evidence/<mã>/`, message commit đúng dạng.

## Thế nào là "xong"

1. Chạy trên phần cứng thật, đúng quy ước.
2. Đã review và merge vào `main`.
3. Có minh chứng trong `docs/evidence/<mã>/`.
4. README của thư mục đã cập nhật cách cấu hình, chạy.
5. Có nháp mục báo cáo tương ứng.

Trạng thái trên Google Sheet: **Đang làm** (có nhánh, hoặc bản thử chưa vào repo) → **Chờ review** (đã mở PR)
→ **Xong** (đã merge và đủ 5 điều kiện). Dừng có chủ đích thì **Tạm hoãn**, ghi lý do.
