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

1. CPU phát valid từ trạng thái FSM mà không đợi ready. Slave có thể kéo ready sẵn hoặc chờ yêu cầu rồi phản hồi.
2. Với valid cao và ready thấp, giữ valid, địa chỉ, hướng và dữ liệu ghi. Read data có thể thay đổi đến trước cạnh hoàn tất. Setup/hold của các đầu vào luôn phải thỏa tại cạnh lấy mẫu.
3. Với ready cao và valid thấp, slave không được tạo side effect. Khi không có valid, không dùng giá trị địa chỉ để suy ra giao dịch.
4. Ghi DMEM duy nhất tại write. Dùng dmem_we_o riêng làm write enable có thể lặp ghi nhiều lần, đặc biệt nguy hiểm với MMIO. Ready cho lệnh ghi mang nghĩa slave đã có thể cam kết lần ghi này.
5. Với lệnh đọc, ready phải đi kèm dữ liệu đúng ngay tại cạnh nhận. Memory đồng bộ có thể chốt địa chỉ trước, sau đó nêu ready cùng dữ liệu trả về. Xem mô hình chạy được tại dv/models/registered_mem_tb.sv.
6. Tại một thời điểm có nhiều nhất một truy cập trên toàn lõi. S0 đợi IMEM, S3 và S5 đợi DMEM. CPU không bảo đảm tiến triển nếu phía nhớ không bao giờ trả ready.

## Ví dụ SB bị chặn hai chu kỳ

| Cạnh lên | valid | ready | we | addr | wdata | store commit | FSM sau cạnh |
|---|---:|---:|---:|---|---|---:|---|
| n | 1 | 0 | 1 | 03 | 15 | 0 | S5 |
| n+1 | 1 | 0 | 1 | 03 | 15 | 0 | S5 |
| n+2 | 1 | 1 | 1 | 03 | 15 | 1 | S0 |
| n+3 | 0 | 1 | 0 | — | — | 0 | Tùy IMEM |

Địa chỉ và dữ liệu trong ví dụ ở hệ hex. Mọi cột ngoại trừ FSM sau cạnh được đọc trước cạnh. Trong S5, thanh ghi B có thể cập nhật lại nhưng IR cố định và RF không ghi nên giá trị giữ nguyên. ALUOut có enable riêng để bảo toàn địa chỉ. Trong S3, data_q chỉ chụp khi load được chấp nhận.

## Reset và ranh giới tích hợp

Khi reset kéo thấp, cả hai valid và we về 0. Bộ nhớ giữ dữ liệu đã commit. Hủy yêu cầu đang chờ, không xóa một store đã hoàn tất. Slave có logic pending phải cùng hủy pending, không trả nhầm dữ liệu của lần trước sau reset. Không dùng valid làm clock. Nếu khác miền clock cần cầu CDC riêng. Nhả reset đồng bộ và kiểm tra recovery/removal tại cấp tích hợp.

Để mô phỏng memory tổ hợp, có thể nối cả hai ready = 1. Vẫn phải chỉ ghi khi d_fire và we. Một SRAM chỉ nhận địa chỉ ở cạnh n và xuất dữ liệu sau cạnh n phải nêu ready cho cạnh n+1 hoặc muộn hơn. Không có SRAM hay slave nào nằm trong số liệu diện tích CPU.
