# RV8bit · ISA gốc và FSM multicycle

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

| op hex | Lệnh | Tác động | Chu kỳ không chờ |
|---|---|---|---:|
| 0 | ADD | R[rd] ← a + b | 4 |
| 1 | SUB | R[rd] ← a − b | 4 |
| 2 | SLT | R[rd] ← 1 nếu signed(a) < signed(b), còn lại 0 | 4 |
| 3 | ADDI | R[rd] ← a + I | 4 |
| 4 | AND | R[rd] ← a & b | 4 |
| 5 | OR | R[rd] ← a OR b | 4 |
| 8 | LB | R[rd] ← DMEM[a + I] | 5 |
| 9 | SB | DMEM[a + S] ← b | 4 |
| A | BEQ | Nếu a = b, PC ← p + S | 3 |
| B | J | PC ← J | 3 |
| 6, 7, C–F | Dành riêng | Hành vi hiện tại quay về fetch sau decode, không ghi RF/DMEM | 2 |

Không dùng mã dành riêng làm lệnh ứng dụng. Khi tính CPI của bài kiểm tra directed cần lưu ý có cả mã dành riêng. Workload mixed chỉ dùng 10 opcode hợp lệ.

## Đường đi trong bộ điều khiển

Mọi lệnh đi qua S0 FETCH rồi S1 DECODE. S0 chỉ chụp IR, OldPC và tăng PC ở cạnh nhận lệnh. S1 nạp toán hạng và tính OldPC + immediate qua ALU chung. BEQ dùng lại kết quả này từ ALUOut cho địa chỉ đích, đồng thời ALU trừ a − b để điều khiển PCWrite.

| Nhóm | Sau S1 | Cạnh có tác động kiến trúc |
|---|---|---|
| R | S6 EXECUTER → S7 ALUWB | Cuối S7 ghi RF |
| ADDI | S8 EXECUTEI → S7 ALUWB | Cuối S7 ghi RF |
| LB | S2 MEMADR → S3 MEMREAD → S4 MEMWB | Cuối S3 chụp byte khi nhận. Cuối S4 ghi RF |
| SB | S2 MEMADR → S5 MEMWRITE | Cuối S5 khi nhận mới ghi bộ nhớ |
| BEQ | S10 BEQ | Cuối S10 khi bằng nhau mới đổi PC |
| J | S9 JUMP | Cuối S9 lấy địa chỉ tuyệt đối |

CPU có thể ở S0, S3, S5 nhiều chu kỳ. Mỗi cạnh valid = 1 và ready = 0 cộng đúng một chu kỳ. Reset giữa lệnh hủy lệnh chưa xong. Không có pipeline, forwarding hay lệnh đang thực hiện song song.

## Ví dụ chạy tay

Xem dv/models/registered_mem_tb.sv. Sau reset r0 = 0. Chương trình 3215, 900B, 8403, 0650, 901C, B00A lần lượt ghi r1 = 21, lưu 21 vào RAM[3], nạp r2 từ RAM[3], cộng r3 = 42, lưu 42 vào RAM[4], sau đó tự nhảy tại PC = 10. Năm lệnh đầu cần 21 chu kỳ nếu không chờ. Slave trả sau một chu kỳ cho từng yêu cầu nên cộng thêm 5 fetch và 3 giao dịch dữ liệu, tổng cộng 29 cạnh hoạt động trước vòng lặp J.
