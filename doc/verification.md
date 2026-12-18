# Kế hoạch kiểm chứng và cách debug

## So sánh ba lớp

1. C++ tự giải mã ISA và tính giá trị thanh ghi, PC, địa chỉ, dữ liệu, hướng giao dịch. RAM kỳ vọng tách khỏi RAM nhận ghi từ DUT. Sau mỗi lệnh đối chiếu đủ tám thanh ghi, PC và toàn bộ RAM. Monitor theo dõi slot lệnh và tác động kiến trúc mỗi chu kỳ. Chỉ testbench có đầu dò retire.
2. Mỗi nhóm chạy cùng chương trình và seed với bốn chế độ trễ. Đối chiếu SHA-256 trace retire với chế độ zero của chính CPU handshake. Trace chứa PC trước, từ lệnh, PC sau, RF, số load và store tích lũy, địa chỉ DMEM và byte ghi nếu có. Ngân sách chu kỳ lấy độc lập từ lịch IF/X trong spec/isa.md rồi cộng số lần chờ IMEM/DMEM. Reset giữa giao dịch được kiểm tra riêng.
3. SVA kiểm tra payload, hai cổng loại trừ nhau, reset, hướng ghi, side effect và rời trạng thái sau giao dịch. Formal trong formal/protocol.sv xét mọi chuỗi dữ liệu và tín hiệu ready nhị phân trong cửa sổ 12 bước với reset thấp bước đầu rồi cao. Chạy async2sync và memory_map trước SAT. Chưa chứng minh vô hạn hoặc liveness.

## Ma trận

| Nhóm | Seed | Biến thể | Mục đích |
|---|---|---|---|
| smoke | 1 | 4 chế độ | Chương trình cố định từ dv/programs/smoke.hex, 70 lệnh |
| directed | 42 | 4 chế độ | 16 opcode, J tới FF, r0, BEQ hai hướng |
| hazards | 42 | 4 chế độ | RAW, LB → SB, LB → ALU, ALU → BEQ, bỏ qua store sai đường |
| boundary | 1 | 4 chế độ | BEQ +2 cả hai hướng, nhiều LB/SB nối tiếp, r0 ghi được |
| offsets | 42 | 4 chế độ | 64 đoạn với các độ dời từ −32 đến +31 |
| alu | 1 | 4 chế độ | 1.024 ADDI phụ thuộc r0, 1.023 lần chồng lấp khi zero-wait |
| mixed | 1, 42, 72953 | 4 chế độ mỗi seed | 1.000 lệnh hợp lệ/seed, địa chỉ quấn vòng |
| reset | 42 | 4 chế độ | Reset khi chờ IF, LB, SB và giữ store đã commit. Có các lần stall cưỡng bức cả trong chế độ zero |
| ALU | vét cạn | chung | 8 mã điều khiển × 256 × 256, cả zero flag |
| Memory | chương trình cố định | hs | Slave đồng bộ trả sau một chu kỳ, kiểm tra RAM và số store |

Các chế độ là zero, one, random (0..8), long (31 chu kỳ chờ liên tiếp mỗi giao dịch). IMEM bất biến trong từng đoạn giữa các reset. Mixed sinh ảnh lệnh trước khi chạy và giới hạn hướng nhảy để tránh các vòng lặp ngẫu nhiên quá ngắn. Không suy ra hiệu năng ứng dụng từ random stream.

`make coverage` chạy 40 ca với instrumentation Verilator, ghi dữ liệu từng ca ở `build/coverage/cases`, dữ liệu gộp ở `merged.dat` và `merged.info`, thống kê tại `summary.rpt`, các điểm chưa hit tại `holes.rpt`. Bộ đếm opcode dựa trên retire trace, còn các cross bin khác chưa được instrument và không được coi là PASS. `make lec` chạy EQY trên RTL hiện tại và mapped netlist FE12; `summary.rpt` ghi rõ số partition và giới hạn proof. `make verify-fe` chạy DV thường, FE12, power, coverage và LEC trong một build rồi ghi `build/acceptance.rpt`; mã thoát khác 0 nếu còn gate bị chặn. Policy `spec/release_policy.json` là DRAFT.

## Quản lý kết quả

make test và make ppa chỉ chạy mã nguồn trong checkout hiện tại bằng cùng ISA scoreboard và cùng workload cố định. build/dv/regress.log có 40 dòng PASS và số chu kỳ/CPI. build/dv/cases chứa log, trace và vector từng bài. Dùng worktree riêng hoặc switch sau make clean nếu cần đo kiến trúc khác. Không cần tag hay các kết quả lưu sẵn.

## Độ bao phủ ở từng lớp

- RTL thuần dùng logic tương đương của các cell. Testbench giữ PC và từ lệnh đã nhận để gắn nhãn retire. C++ tự lấy lệnh theo PC kỳ vọng và kiểm tra tám thanh ghi, lệnh đã nhận, bus và bộ nhớ. SVA kiểm tra lựa chọn one-hot, thanh ghi đích và lịch BEQ. SAT 12 bước kiểm tra giao thức và đích J, cho phép cả hai hướng BEQ. Không coi đây là chứng minh toàn ISA.
- Netlist SKY130 HD dùng model FUNCTIONAL của PDK trong Icarus. Chạy slave đồng bộ và phát lại 5 luồng giao dịch zero-wait mỗi phiên bản. Kiểm tra valid, we, địa chỉ hợp lệ và byte ghi ở từng cạnh. Kiểm tra gate không quan sát toàn bộ RF bên trong và không thay thế formal equivalence hay SDF.
- File .vec dùng dữ liệu trả về giữ nguyên giữa hai lần đọc. RTL chính vẫn bơm dữ liệu thay đổi khi không giao dịch để kiểm tra bắt nhầm dữ liệu. Không tái sử dụng bài reset và offsets nhiều đoạn cho đo năng lượng.

## Điều tra lỗi

Để xem smoke waveform, chạy các lệnh dưới đây ở thư mục gốc. Chú ý make wave bắt đầu một lần chạy mới và xóa kết quả cũ. Nếu đang debug một regression hiện tại, đọc build/dv/cases trước.

    WAVES=1 build/dv/obj/Vtb mixed random 42 build/debug
    gtkwave build/debug.vcd

Đọc log và .retire trong build/dv/cases. Tìm cạnh valid && !ready, so địa chỉ với cạnh kế. Kiểm tra cạnh fire và đếm dmem_we_o && dmem_valid_o && dmem_ready_i. Cuối cùng so PC và RF sau lệnh. Nếu SAT có phản ví dụ, mở build/formal/protocol.vcd.

Icarus 12 có thể cảnh báo constant selects trong always_comb của extend.sv và lấy toàn bộ bit trong sensitivity list. Yosys báo chuyển regs thành register array. Các thông báo này đã xuất hiện trong bài kiểm tra. Mọi lỗi biên dịch hoặc assertion đều làm dừng lệnh.
