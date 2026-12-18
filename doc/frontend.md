# Quy trình đo và nghiệm thu Frontend

## Phạm vi

Đo lõi riscv_mini với hai cổng nhớ handshake. Dữ liệu mô phỏng bao gồm các tình huống nhận ngay và chờ. Trong mọi tình huống, valid/ready vẫn là một phần của giao thức.

Chỉ tổng hợp logic CPU. Cả hai ready là cổng vào tự do khi synth. Memory model, scoreboard và đầu dò trạng thái nằm trong DV. Area trong báo cáo là diện tích cell.

## Các biến đã chốt

| Yếu tố | Giá trị |
|---|---|
| Công cụ | OpenLane 2.3.10 Classic, linux/amd64, image theo digest trong tools/ol.py |
| Công nghệ | sky130A, sky130_fd_sc_hd, open_pdks 0fe599b2afb6708d281543108caf8310912f54af |
| Synthesis | Yosys 0.46 trong image, AREA 0, resource sharing bật, cùng thứ tự file |
| STA | OpenSTA 2.6.0, ideal clock, không có RC trích xuất |
| PVT | TT 25°C 1,80 V, SS 100°C 1,60 V, FF −40°C 1,95 V |
| Clock | clk_i, 10 ns, uncertainty 0,25 ns, transition 0,15 ns |
| I/O | Input và output min/max 2 ns, reset 2 ns, tải mỗi output 33,442 fF, driver inv_2 |
| Giới hạn | Transition 0,75 ns, capacitance 0,20 pF, fanout 10 |
| Cổng handshake | Hai input ready và hai output valid đều có ràng buộc timing |
| Điều kiện dừng | --to OpenROAD.STAPrePNR, không chạy floorplan |

Min/max I/O, reset và tải là giả định thí nghiệm. Trước tích hợp cần xác nhận lại các giá trị, đặc biệt dấu output delay min theo hold của thiết bị nhận, đồng bộ nhả reset và ngân sách memory. Không áp dụng false path hay multicycle path chỉ vì CPU dùng nhiều chu kỳ một lệnh.

## Đúng 12 bước

| Bước | Tên trong OpenLane | Bằng chứng |
|---:|---|---|
| 01 | Verilator.Lint | Đọc RTL và cảnh báo |
| 02 | Checker.LintTimingConstructs | Timing constructs |
| 03 | Checker.LintErrors | Lỗi |
| 04 | Checker.LintWarnings | Cảnh báo |
| 05 | Yosys.JsonHeader | Header và ports |
| 06 | Yosys.Synthesis | Mapping, stat.rpt, stat.json, riscv_mini.nl.v |
| 07 | Checker.YosysUnmappedCells | Cell chưa map |
| 08 | Checker.YosysSynthChecks | Structural check |
| 09 | Checker.NetlistAssignStatements | Assign trong netlist |
| 10 | OpenROAD.CheckSDCFiles | Cấu hình SDC |
| 11 | OpenROAD.CheckMacroInstances | Kiểm tra macro |
| 12 | OpenROAD.STAPrePNR | Setup, hold, electrical theo corner |

Thứ tự này dành riêng cho flow đã khóa. Tên lệnh quyết định điểm dừng. Log in các dòng Skipping step sau bước 12 là bình thường. Mỗi thư mục bước phải có state_out.json. Cấu hình liệt kê chín tổ hợp nom/min/max với ba PVT. Trước layout, OpenLane loại file timing trùng nên chỉ chạy ba PVT độc lập, lưu dưới nom_*. Script yêu cầu đủ cả ba.

Sau flow, syn/ports.tcl đọc lại netlist, cùng SDC và Liberty bằng OpenSTA. Lệnh này không thay cell, không bổ sung bước PD. Chạy max/min với -from trên từng ready và -to trên từng valid. Truy vấn global phải khớp với bước 12 trong 0,00001 ns. Các report gốc nằm ở `build/fe/ports/<corner>/*.rpt`.

## Quy tắc quyết định

- make check kiểm tra SHA-256 các file khóa, thứ tự file và SDC. Các thông số clock, uncertainty, library, PVT, I/O, mapping strategy và target được giữ nguyên. Lock cập nhật hash cho thay đổi tổ chức output, script mount và truy vấn. Không dùng hash profile khác làm bằng chứng tự động cho phép đo công bằng.
- make fe và make ppa bắt đầu bằng clean, ghi branch/commit/hash nguồn vào build/run.log. Synthesis dùng nguồn snapshot tạm chỉ đọc dưới /work, output ghi trực tiếp vào build/fe. Snapshot bị dọn sau khi công cụ hoàn tất.
- Kiểm tra đúng 12 step và state_out.json ở từng bước, ba PVT độc lập, tính hợp lệ của cấu hình resolved và các metric. Setup/hold WS không âm, TNS không khác 0, số vi phạm timing và điện bằng 0. Lỗi cấu trúc và cảnh báo check_setup được bộ lọc kiểm tra. Một lần timing FAIL vẫn giữ native logs; make ppa đo power nếu cấu trúc netlist hợp lệ, sau đó trả exit khác 0.
- Điều kiện chưa thay đổi trong spec/targets.json. Area và power chưa có budget bắt buộc. Trước route mới có ước tính pre-PnR; không diễn giải là silicon sign-off.

## Đọc report gốc

build/fe/06-yosys-synthesis có stat.rpt, netlist và synthesis log. build/fe/12-openroad-staprepnr/summary.rpt và các thư mục nom_* chứa max.rpt, min.rpt, checks.rpt, power.rpt, violator_list.rpt và các report timing. Bảng build/fe/criteria.rpt chỉ liệt kê kết quả kiểm tra của lần chạy này. Các đường handshake truy vấn bổ sung ở build/fe/ports/<corner>/*.rpt. Sai lệch global STA vượt 0,00001 ns làm lỗi kiểm tra. Không có dữ liệu của lần chạy khác trong build.

## Công suất từ hoạt động cấp cổng

make ppa biên dịch netlist vừa map với model FUNCTIONAL của PDK, kiểm tra registered slave và phát lại năm vector đã được scoreboard kiểm tra. Bài ALU, smoke và mixed seed 1, 42, 72953 dùng bộ nhớ zero-wait. Kiểm kê cell và Liberty area, cấm cell trong no_synth.cells và drc_exclude.cells. VCD annotate đủ chân cell và 55 bit cổng top. Dùng clock 10 ns, TT 25°C, 1,80 V. Các *.rpt mỗi workload là output report_power gồm internal, switching, leakage. build/power/summary.rpt chứa CPI, công suất và năng lượng. Với P tính bằng mW thì E (pJ/lệnh) = P × 10 × cycles / instructions. Khi gộp mixed, lấy tổng năng lượng chia tổng thời gian hoặc tổng lệnh như tương ứng.

Mô hình VCD chức năng chưa có SDF, clock tree hoặc RC đi dây. Chưa đo năng lượng memory ngoài lõi. Cùng workload và điều kiện PVT mới có thể đối chiếu giữa các Git checkout.

`make verify-fe` dùng policy DRAFT riêng tại `spec/release_policy.json`; không đổi `spec/targets.json` hoặc 12 bước FE. Bảng `build/acceptance.rpt` đọc metric đầy đủ độ chính xác từ state OpenLane và `build/power/summary.json`. Trạng thái BLOCKED có thể xuất hiện khi thiếu LEC toàn phần, functional coverage, STA mở rộng hoặc phê duyệt chính sách. `make release VERSION=...` chạy lại cùng chuỗi nghiệm thu, và chỉ xuất gói `FE_RELEASE_ACCEPTED — READY_FOR_PD` khi toàn bộ gate bắt buộc PASS. Các bước backend không nằm trong lệnh này.
