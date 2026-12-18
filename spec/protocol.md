# Hợp đồng tích hợp IMEM và DMEM

Top là riscv_mini. CPU là phía phát yêu cầu. Hai cổng dùng cùng clk_i và cùng quy tắc hoàn tất một pha. Không có ID, hàng đợi, lỗi bus, burst, timeout phần cứng, kênh phản hồi tách riêng hoặc CDC. Không thể nối thẳng vào một giao tiếp có ready mang nghĩa nhận địa chỉ rồi trả dữ liệu sau.

| Chân | Hướng từ CPU | Rộng | Ý nghĩa |
|---|---|---:|---|
| clk_i | vào | 1 | Lấy mẫu cạnh lên |
| rst_ni | vào | 1 | Reset thấp bất đồng bộ, bên tích hợp đồng bộ nhả reset |
| imem_valid_o | ra | 1 | Fetch đang yêu cầu |
| imem_ready_i | vào | 1 | Lệnh hợp lệ tại cạnh này |
| imem_addr_o | ra | 8 | Địa chỉ byte của lệnh |
| imem_rdata_i | vào | 16 | Hai byte lệnh little-endian |
| dmem_valid_o | ra | 1 | Đang yêu cầu truy cập dữ liệu |
| dmem_ready_i | vào | 1 | Hoàn tất truy cập tại cạnh này |
| dmem_we_o | ra | 1 | 1 ghi, 0 đọc khi dmem_valid_o = 1 |
| dmem_addr_o | ra | 8 | Địa chỉ byte |
| dmem_wdata_o | ra | 8 | Dữ liệu ghi |
| dmem_rdata_i | vào | 8 | Byte đọc |

## Quy tắc tại cạnh lên

    i_fire  = imem_valid_o && imem_ready_i
    d_fire  = dmem_valid_o && dmem_ready_i
    write   = d_fire && dmem_we_o
    read    = d_fire && !dmem_we_o

1. CPU phát valid từ trạng thái pipeline mà không đợi ready. Slave có thể kéo ready sẵn hoặc chờ yêu cầu rồi phản hồi.
2. Với valid cao và ready thấp, giữ valid, địa chỉ, hướng và dữ liệu ghi. Read data có thể thay đổi đến trước cạnh hoàn tất. Setup/hold của các đầu vào luôn phải thỏa tại cạnh lấy mẫu.
3. Với ready cao và valid thấp, slave không được tạo side effect. Khi không có valid, không dùng giá trị địa chỉ để suy ra giao dịch.
4. Ghi DMEM duy nhất tại write. Dùng dmem_we_o riêng làm write enable có thể lặp ghi nhiều lần, đặc biệt nguy hiểm với MMIO. Ready cho lệnh ghi mang nghĩa slave đã có thể cam kết lần ghi này.
5. Với lệnh đọc, ready phải đi kèm dữ liệu đúng ngay tại cạnh nhận. Memory đồng bộ có thể chốt địa chỉ trước, sau đó nêu ready cùng dữ liệu trả về. Xem mô hình chạy được tại dv/models/registered_mem_tb.sv.
6. Tại một thời điểm có nhiều nhất một truy cập trên toàn lõi. IF phát khi X trống hoặc chứa ALU, mã dành riêng hay BEQ không nhảy. LB/SB chặn IF từ lúc X phát yêu cầu tới cạnh hoàn tất. J và BEQ nhảy chặn IF một chu kỳ. CPU không bảo đảm tiến triển nếu phía nhớ không bao giờ trả ready.
7. IMEM có thể giữ valid cao qua hai cạnh hoàn tất liên tiếp. Mỗi cạnh valid && ready là một giao dịch riêng. Slave phải phát hiện handshake theo cạnh clock, không dùng cạnh lên của valid. Nếu IF bị chặn, một lệnh ALU cũ trong X được phép hoàn tất một lần.
8. Payload không có nghĩa khi valid thấp. Địa chỉ DMEM bị ép 0 khi không truy cập, dữ liệu ghi bị ép 0 khi không store. Các trường X chưa dùng có thể chưa khởi tạo sau reset. Việc ghi RF và yêu cầu DMEM được chặn bằng trạng thái hợp lệ.

## Ví dụ SB bị chặn hai chu kỳ

| Cạnh lên | valid | ready | we | addr | wdata | store commit | Trạng thái sau cạnh |
|---|---:|---:|---:|---|---|---:|---|
| n | 1 | 0 | 1 | 03 | 15 | 0 | X chờ DMEM |
| n+1 | 1 | 0 | 1 | 03 | 15 | 0 | X chờ DMEM |
| n+2 | 1 | 1 | 1 | 03 | 15 | 1 | X trống |
| n+3 | 0 | 1 | 0 | — | — | 0 | Tùy IMEM |

Địa chỉ và dữ liệu trong ví dụ ở hệ hex. Mọi cột ngoại trừ Trạng thái sau cạnh được đọc trước cạnh. X giữ các trường cần thiết và RF không ghi trong lúc chờ. Địa chỉ là tổng tổ hợp từ RF và immediate. Dữ liệu LB được ghi thẳng vào RF tại cạnh chấp nhận.

## Ngân sách tích hợp ở 100 MHz

Địa chỉ DMEM nay đi từ RF qua bộ cộng tới cổng ra ngay trong X. IMEM valid phụ thuộc quyết định BEQ. Thiết kế không dùng ready để sinh valid. Đánh giá lại đường khứ hồi nếu slave tổ hợp tạo ready hoặc dữ liệu trực tiếp từ các tín hiệu này. SDC cấp lõi giả định delay vào và ra 2 ns. Một bộ nhớ đồng bộ có thể trả ready muộn cùng dữ liệu. Đo ở cấp tích hợp trước khi kết luận toàn hệ chạy được 100 MHz.

## Reset và ranh giới tích hợp

Khi reset kéo thấp, cả hai valid và we về 0. Bộ nhớ giữ dữ liệu đã commit. Hủy yêu cầu đang chờ, không xóa một store đã hoàn tất. Slave có logic pending phải cùng hủy pending, không trả nhầm dữ liệu của lần trước sau reset. Không dùng valid làm clock. Nếu khác miền clock cần cầu CDC riêng. Nhả reset đồng bộ và kiểm tra recovery/removal tại cấp tích hợp.

Để mô phỏng memory tổ hợp, có thể nối cả hai ready = 1. Vẫn phải chỉ ghi khi d_fire và we. Một SRAM chỉ nhận địa chỉ ở cạnh n và xuất dữ liệu sau cạnh n phải nêu ready cho cạnh n+1 hoặc muộn hơn. Không có SRAM hay slave nào nằm trong số liệu diện tích CPU.
