# RV8bit · ISA và pipeline IF/X

RV8bit dùng ISA riêng, không tương thích RISC-V chuẩn. Một từ lệnh rộng 16 bit, địa chỉ byte 8 bit. IMEM và DMEM có không gian địa chỉ riêng. Bản này chỉ tổng hợp lõi. Đơn vị tích hợp cung cấp bộ nhớ. Tám thanh ghi 8 bit đều ghi được, kể cả r0. Reset đặt PC và các thanh ghi về 0.

## Cách giải mã

Gọi p là địa chỉ byte của từ lệnh vừa được chấp nhận. Lấy byte thấp tại p, byte cao tại (p + 1) mod 256. Mặc định PC chuyển thành (p + 2) mod 256. RTL không ép địa chỉ chẵn. Địa chỉ và kết quả số học đều lấy 8 bit thấp. Không có cờ tràn hay ngoại lệ căn chỉnh.

| Tên | Trường |
|---|---|
| op | instr[15:12] |
| rd | instr[11:9] |
| a | R[instr[8:6]] |
| b | R[instr[5:3]] |
| I | Mở rộng dấu instr[5:0] lên 8 bit, từ −32 tới 31 |
| S | Ghép {instr[11:9], instr[2:0]} rồi mở rộng dấu 6 bit |
| J | instr[7:0] tuyệt đối |

| op hex | Lệnh | Tác động | Khoảng cách giữa hai fetch thành công khi không chờ |
|---|---|---|---:|
| 0 | ADD | R[rd] ← a + b | 1 |
| 1 | SUB | R[rd] ← a − b | 1 |
| 2 | SLT | R[rd] ← 1 nếu signed(a) < signed(b), còn lại 0 | 1 |
| 3 | ADDI | R[rd] ← a + I | 1 |
| 4 | AND | R[rd] ← a & b | 1 |
| 5 | OR | R[rd] ← a OR b | 1 |
| 8 | LB | R[rd] ← DMEM[a + I] | 2 |
| 9 | SB | DMEM[a + S] ← b | 2 |
| A | BEQ | Nếu a = b, PC ← p + S | 1 nếu không nhảy, 2 nếu nhảy |
| B | J | PC ← J | 2 |
| 6, 7, C–F | Dành riêng | Không ghi RF/DMEM | 1 |

## Hai tầng IF và X của v0.1.1

IF giải mã song song với nhận lệnh. Tại i_fire, CPU lưu các trường điều khiển, thanh ghi đích và hai địa chỉ đọc one-hot. Với BEQ, IF tính trước p + S từ đúng PC của lệnh, cộng modulo 256. Với J lưu địa chỉ tuyệt đối. Với ADDI hoặc truy cập bộ nhớ lưu immediate đã mở rộng. Các đầu dò PC và instruction đầy đủ nằm trong testbench. Không có tầng giải mã bổ sung.

X đọc RF, chạy ALU, so sánh BEQ, tính địa chỉ dữ liệu và commit theo loại lệnh. valid_q bảo vệ các trường chưa reset. Một slot X chỉ hoàn tất một lần. RF ghi cạnh lên và đọc tổ hợp nên lệnh kế tiếp thấy kết quả vừa ghi.

- ALU, mã dự phòng và BEQ không nhảy cho phép nhận lệnh mới ngay tại cạnh retire. Nếu IF phải chờ, lệnh cũ vẫn kết thúc và X trống.
- J hoặc BEQ nhảy chặn IF khi chuyển PC sang đích. Không phát yêu cầu sai đường. Kể cả BEQ có offset +2, hướng nhảy quyết định chi phí.
- X của LB/SB dùng bộ cộng địa chỉ riêng. Khi DMEM đã sẵn sàng, d_fire và retire diễn ra ở cạnh cuối chu kỳ X đầu tiên. Khi chờ, giữ bộ chọn RF, immediate, rd và hướng. Không ghi RF trong lúc chờ. Dữ liệu địa chỉ và store vì thế vẫn ổn định. Chỉ có một giao dịch toàn lõi.

Một đoạn chạy từ reset đến retire cuối cần N + 1 + M + T − B + W chu kỳ. N là số lệnh, M là số LB/SB, T là tổng J và BEQ taken. B bằng 1 khi lệnh cuối thuộc M hoặc T vì không cần refill tiếp. W là số lần chờ của các giao dịch thuộc đoạn. Với nhiều đoạn, cộng từng đoạn và bỏ cạnh reset cùng giao dịch hủy. Ba ADD liên tiếp không chờ cần 4 chu kỳ. Năm lệnh đầu của registered_mem_tb gồm ADDI, SB, LB, ADD, SB cần 8 chu kỳ không chờ, hoặc 16 khi mỗi lần đọc lệnh và truy cập dữ liệu chờ một chu kỳ.
