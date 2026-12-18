# RV8bit · IF/X · Front-end 100 MHz

Lõi CPU hai tầng IF/X, ISA riêng 8 bit, lệnh 16 bit, hai giao tiếp Harvard valid/ready. Mỗi checkout đo chính RTL của checkout đó bằng một bộ DV, synthesis và power độc lập. Không có bộ nhớ trong lõi, SoC hay layout.

## Chạy

Linux x86-64, Python ≥ 3.10, Git, GNU Make, Bash, g++, Verilator 5, Icarus Verilog, Yosys. Đối với FE12/power cần Docker, curl, zstd và thư viện SKY130 đã khóa.

    sudo apt-get install build-essential python3 git verilator iverilog yosys curl zstd
    make setup-fe
    make doctor
    make ppa JOBS=4

Nếu đã có Docker image và PDK đúng revision, bỏ qua setup. Có thể đặt SKY130_PDK_ROOT trỏ tới thư mục cha sky130A; mặc định dùng ${XDG_CACHE_HOME:-$HOME/.cache}/rv8bit/pdk/<revision> hoặc thư mục Volare. Cache nằm ngoài build. Lần clean đầu, PDK hợp lệ cũ tại build/pdk/<revision> được chuyển sang cache ngoài. Không tải lại khi clean.

| Lệnh | Phạm vi |
|---|---|
| make ppa | Xóa dữ liệu sinh trước đó, DV + formal + FE12 + power hoạt động |
| make test | Xóa dữ liệu sinh trước đó, DV + formal (không cần PDK) |
| make fe | Xóa dữ liệu sinh trước đó, synthesis + FE12 STA |
| make wave | Xóa dữ liệu sinh trước đó, smoke với waveform |
| make clean | Xóa build và openlane/runs sinh cũ, bảo toàn PDK ngoài project |
| make doctor | Kiểm tra PDK và tool image |
| make check | Kiểm tra SHA-256 điều kiện FE12 đã khóa |
| make coverage | 40 ca instrumented; dữ liệu line/branch/toggle và retire opcode |
| make lec | FE12 rồi EQY; báo rõ partition chưa chứng minh |
| make verify-fe | DV, FE12, power, coverage, LEC và bảng nghiệm thu trong một build |
| make release VERSION=... | Chạy toàn bộ nghiệm thu FE; chỉ đóng gói khi acceptance PASS |
| make verify-pd-input FE_RELEASE=/đường/dẫn/tuyệt/đối | Kiểm tra hash và trạng thái gói FE đã nghiệm thu, không chạy backend |

Mỗi lệnh chạy bắt đầu từ build trống. Mỗi lần chạy chỉ có một bộ kết quả. Khi thất bại, giữ các log từ lần chạy hiện tại và báo exit code khác 0. Không có RUN_TAG. Dùng các lệnh từ thư mục gốc repo.

## Đọc trực tiếp dữ liệu sinh ra

| File hoặc thư mục | Ý nghĩa |
|---|---|
| build/run.log | Tên nhánh, commit, SHA-256 nguồn, các phase và kết quả cuối |
| build/check.log | Kiểm tra lock và unit test script |
| build/dv/lint.log | Lint RTL |
| build/dv/alu.log, memory.log | Test ALU vét cạn và memory đồng bộ |
| build/dv/regress.log | 40 case, số lệnh, chu kỳ, CPI từng case |
| build/dv/cases/ | Log từng case, trace retire và vector dùng cho power |
| build/formal/protocol.log | SAT 12 bước |
| build/fe/openlane.log | Log OpenLane toàn flow |
| build/fe/06-yosys-synthesis/ | Netlist mapped, stat.rpt, synth log |
| build/fe/12-openroad-staprepnr/ | summary.rpt và các thư mục nom_ss, nom_tt, nom_ff |
| build/fe/criteria.rpt | Kiểm tra timing và vi phạm điện tại ba PVT |
| build/fe/ports/ | max/min path của bốn cổng valid/ready |
| build/power/summary.rpt | Tổng hợp power và energy/instruction của chính netlist vừa synth |
| build/power/*.rpt | OpenSTA report_power cho từng workload |
| build/power/*.gate.log, *.vcd | Kiểm tra giao dịch và waveform dùng cho power |
| build/coverage/summary.rpt, holes.rpt | Coverage đo được và điểm còn mở |
| build/lec/summary.rpt | Phạm vi proof EQY và partition còn mở |
| build/acceptance.rpt | Kết luận từng gate theo policy DRAFT |

OpenLane sinh thêm các tệp state/config JSON, script Tcl, SDF và intermediate theo yêu cầu công cụ. Giữ nguyên chúng trong bước tương ứng. Không tạo dashboard HTML, bảng so sánh tự động, database run hay thư mục lịch sử.

## Git và vòng lặp tối ưu

Git không tự dọn các file bị ignore khi switch. Nếu dùng một checkout:

    make clean
    git switch <branch>
    make ppa JOBS=4

Có thể dùng `git worktree add ../RV8bit-baseline <branch-baseline>` để mở checkout độc lập; mỗi worktree có build riêng. Không chép dữ liệu sinh từ worktree này sang worktree khác. Khi muốn so sánh, đọc cùng loại report trực tiếp ở hai worktree. Không bắt buộc có tag hay kết nối GitHub để chạy.

make ppa PASS có nghĩa là DV/formal giới hạn, structural checks, timing/electrical FE12 và gate activity đạt. Area, power và CPI là số đo theo workload, chưa có ngân sách nghiệm thu riêng. Kết quả dừng ở OpenROAD.STAPrePNR, chưa có floorplan, CTS, ký sinh route hoặc physical sign-off. Cần xác nhận ngân sách I/O bộ nhớ và reset khi tích hợp.

Tài liệu: [ISA](spec/isa.md), [Protocol](spec/protocol.md), [DV](doc/verification.md), [FE12 và PPA](doc/frontend.md), [Nguồn](SOURCE.md).

Policy nghiệm thu đầy đủ vẫn là DRAFT tại `spec/release_policy.json`.
`make release VERSION=...` dùng cùng chuỗi nghiệm thu đầy đủ như
`make verify-fe`, rồi chỉ xuất gói `FE_RELEASE_ACCEPTED` khi mọi gate bắt buộc
PASS. Gói bàn giao giữ netlist, SDC, cấu hình, nguồn, hash và bằng chứng của
cùng run. Hiện LEC toàn phần, functional cross coverage, STA bổ sung và
policy DRAFT còn chặn release. Các lệnh backend đã tạm dừng theo phạm vi FE.
