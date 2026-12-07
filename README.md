# Error Simulator

Chương trình mô phỏng các thông báo lỗi Windows bằng Python.

## Cấu hình

- Tổng số thông báo tối đa: 250
- Thời gian giữa các lần tạo: 650 ms
- Giao diện chính: Tkinter, kích thước 430 × 430
- Hộp thoại lỗi: Windows MessageBoxW
- Giới hạn số hộp thoại đang mở: 120

## Các mốc xác nhận

| Số hộp thoại đang mở | Xác nhận |
|---:|---|
| 45 | YES / NO |
| 65 | YES / NO |
| 120 | YES / NO |

- YES: tiếp tục mô phỏng.
- NO: dừng tạo thông báo mới.
- Mỗi mốc chỉ hỏi một lần trong mỗi lượt chạy.
- Bộ đếm giảm khi người dùng đóng một hộp thoại.

## Điều khiển

- **BẮT ĐẦU:** bắt đầu hoặc tiếp tục tạo thông báo.
- **DỪNG NGAY:** dừng tạo thông báo mới.
- **ĐÓNG TẤT CẢ:** dừng tạo mới và gửi lệnh đóng các hộp thoại lỗi của chương trình.

## Chạy chương trình

Yêu cầu Windows và Python 3 trở lên.

```powershell
py error_simulator.py
```

## Lưu ý

Đây là mô phỏng giao diện, không phải thông báo lỗi hệ thống thật. Việc mở nhiều hộp thoại có thể gây khó thao tác trên Windows. Chương trình giới hạn tối đa 120 hộp thoại đang mở và sẽ chờ người dùng đóng bớt trước khi tạo thêm.
## Link tải python

https://www.python.org/downloads/
