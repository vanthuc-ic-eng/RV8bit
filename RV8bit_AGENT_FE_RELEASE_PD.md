# RV8bit | Nhiệm thu Front-end và triển khai Physical Design

**Chỉ thị triển khai cho coding agent trong repo RV8bit**

Đối tượng là CPU IP `riscv_mini`, pipeline IF/X hai tầng có handshake, SKY130 HD, 100 MHz. Đọc toàn bộ trước khi sửa. Tài liệu mô tả công việc cần thực hiện. Mọi trạng thái nghiệm thu phải được xác định lại bằng lần chạy của chính checkout đích.

## 1. Nhiệm vụ và nguyên tắc

Thực hiện hai phần liên tiếp trong cùng repository. Phần A hoàn thiện kiểm chứng, kiểm tra điều kiện nghiệm thu và đóng gói netlist FE. Phần B thêm `pd/`, nhập đúng netlist đó và thực hiện từng công đoạn vật lý. Cần có thể chạy từng mốc để học và debug, cũng như chạy trọn luồng trong một lệnh.

1. Giữ nguyên RTL, ISA, timing contract và hành vi memory của pipeline. Không lấy RTL từ nhánh khác. Giữ nguyên nhánh multicycle có handshake làm tài liệu đối chứng riêng. Không thay đổi branch, tag, commit, push hoặc tạo PR nếu chủ dự án chưa yêu cầu.
2. Dùng đúng checkout Clean FE12. Một worktree, một `build/` cho một lần chạy. Tự dọn kết quả cũ trước lần chạy mới. Không HTML, dashboard, thư mục theo giờ, RUN_TAG do người dùng quản lý, latest, lịch sử, A/B tự động, netlist hay report của phiên bản khác. Dùng log và RPT gốc. Giữ JSON, Tcl, DEF, ODB, SPEF và dữ liệu máy cần cho công cụ.
3. Không giảm clock, thay corner, nới tải hoặc uncertainty, đặt false path, disable timing arc, thêm multicycle path, loại điểm coverage, sửa thư viện hay sửa bộ chấm để tạo PASS. Phát hiện lỗi cần thay RTL thì giữ bằng chứng, đề xuất ECO và dừng việc cấp release cho thiết kế đó.
4. Làm đến kết quả chạy thật trong khả năng môi trường. Nếu thiếu công cụ, tiếp tục hoàn thiện mã, test độc lập và báo phần chưa chạy. Không dùng log mẫu, ảnh, dữ liệu tham chiếu hoặc exit code 0 của trình chạy làm bằng chứng thay cho kết quả kiểm tra.
5. Phạm vi là hardening một block CPU số. Không thêm SRAM, cache, bus, accelerator, pads, seal ring, package hoặc nhiều miền nguồn. Không gắn nhãn tape-out ready cho luồng thực hành này.

**Thứ tự ưu tiên** là bảo toàn chức năng và khả năng truy vết, đạt timing/electrical, đạt ràng buộc tích hợp, rồi tối ưu diện tích và năng lượng. Bất kỳ điều kiện bắt buộc chưa được chứng minh đều phải ngăn phát hành chính thức.

## 2. Kiểm tra đúng dự án trước khi viết code

`main` tại [commit đã đối chiếu](https://github.com/vanthuc-ic-eng/RV8bit/tree/8197a4c56b5401edb1c15747ab3f184588e55d16) có cấu trúc cũ. Bản làm việc cần là Clean FE12 pipeline. Nhánh trên máy người dùng trước đây là `v0.1.0/pipeline_upgrade`, nội dung đã nâng lên v0.1.1. Xác định bằng mã nguồn và cấu hình, tên branch chỉ là gợi ý. Không tự checkout GitHub main đè lên thay đổi local.

```bash
git rev-parse --show-toplevel
git status --short --branch
git rev-parse HEAD
git worktree list
git diff --stat
git diff --cached --stat
git ls-files -- build openlane/runs
make help
make check
make doctor
```

Đọc hướng dẫn repo nếu có. Lưu lại các file đã được chủ dự án thay đổi trước khi agent bắt đầu bằng danh sách và hash. Kiểm tra thư mục chứa dữ liệu chuẩn bị xóa. Không chạy clean trên thư mục chứa file người dùng chưa phân loại. Không dùng `git clean -fdx`, reset hoặc ghi đè hàng loạt.

| Dấu hiệu | Cách xử lý |
|---|---|
| Có `scripts/run.py`, `scripts/activity.py`, Makefile có `ppa`, `fe`, `test`, `wave` | Đọc mã triển khai, kiểm tra thêm đặc điểm RTL bên dưới |
| Controller có `valid_q`, `retire`, `allow_if`, `redirect_o`, datapath có `sel_a_q`, `sel_b_q` | Xác nhận pipeline IF/X cùng spec và file list |
| Controller S0…S10, `old_pc_q`, `state_q` kiểu multicycle | Dừng nhập thay đổi lên checkout này. Xác định worktree pipeline đã có trên máy |
| Có `scripts/dashboard.py`, `make ab`, dependency tag v0.0.0, `build/fe/latest` trong script | Kiểm tra lại phiên bản. Chuyển phần quản lý build sang Clean FE12 trên đúng nhánh pipeline trước, không trộn hai trình điều phối |
| RTL/SDC hoặc công cụ khác bản đã tham chiếu | Ghi chênh lệch, đọc lại đặc tả và chạy lại kiểm thử. Không tự gán kết quả cũ cho mã mới |

Đọc theo thứ tự `spec/isa.md`, `spec/protocol.md`, `spec/targets.json`, `spec/fe.lock.json`, `flist/rtl_synth.f`, `constraints/riscv_mini.sdc`, `openlane/config.json`, `Makefile`, `scripts/run.py`, `scripts/fe.py`, `tools/ol.py`, `scripts/regress.py`, `scripts/activity.py`, `syn/ports.tcl`, `syn/activity.tcl`, `dv/`, `formal/` và `sva/`.

### 2.1. Các đặc điểm phải giữ

- ISA riêng, lệnh 16 bit, địa chỉ byte 8 bit, RF 8×8, r0 ghi được. PC tăng 2 và quấn modulo 256. Có 10 opcode hợp lệ và 6 mã dành riêng. Tra chính xác cách tạo immediate và hành vi từng opcode theo spec.
- Cùng `clk_i`, reset thấp bất đồng bộ `rst_ni`. Bên tích hợp chịu trách nhiệm nhả reset đồng bộ. Một giao dịch tối đa trên toàn lõi. Hai cổng IMEM và DMEM dùng valid/ready hoàn tất một pha. Khi đọc, dữ liệu phải đúng tại cạnh chấp nhận.
- IF có thể nhận liên tiếp. BEQ không nhảy cho phép refill. J và BEQ nhảy chặn fetch sai hướng. LB/SB chặn IF. Không yêu cầu hai transfer liên tiếp phải có một chu kỳ valid thấp ở IMEM.
- Các trường payload X không reset phải được bảo vệ bởi trạng thái hợp lệ. Tránh ép về 0 trong formal để che lỗi. Kiểm tra `SCL_sky130_fd_sc_hd` và `USE_POWER_PINS`. Thiết kế có đường RTL hành vi và đường dùng cell thư viện trực tiếp, cần kiểm tra cả hai.
- Cùng OpenLane 2.3.10 Classic, sky130A, sky130_fd_sc_hd, amd64, cùng digest, PDK và Liberty của `tools/ol.py`. Không đổi `AREA 0`, resource sharing, file list, clock hoặc macro synth. Kiểm tra lock gốc bằng SHA-256, ghi hash của file đầu vào thực tế và cấu hình resolved. Tên profile cũ có chữ multicycle do dùng chung điều kiện đo, không suy kiến trúc từ tên này.

### 2.2. Mốc đối chiếu khi debug

Kết quả cũ của pipeline Clean FE12 dưới điều kiện đã nêu, chỉ dùng phát hiện sai lệch. Không đặt các số này vào mã sản xuất, test fixture PASS hay report của lần chạy mới.

| Đại lượng | Giá trị đã từng đo |
|---|---:|
| DV | 40 ca, 17.580 retire tính cả các bài lặp |
| ALU | 524.288 tổ hợp |
| Netlist | 615 cell, 7.567,2576 µm² |
| SS 100 °C 1,60 V, setup / hold | +2,484340 / +0,756487 ns |
| TT 25 °C 1,80 V, setup / hold | +4,969414 / +0,252900 ns |
| FF −40 °C 1,95 V, setup / hold | +5,243956 / +0,076179 ns |
| Mixed không chờ | 4.099 chu kỳ cho 3.000 lệnh |
| Power TT gộp / năng lượng | 0,82392075 mW / 11,257504 pJ mỗi lệnh |

Nếu số liệu lệch, so hash nguồn, seed, phiên bản mô phỏng, define, resolved config, timing model và netlist trước khi giải thích bằng kiến trúc. Đường SS đã từng đi từ RF qua quyết định nhánh về PC. Dùng startpoint và endpoint thật trong lần chạy mới, không phụ thuộc tên instance đánh số.

## 3. Thiết kế giao diện lệnh và quản lý build

### 3.1. Hợp đồng Makefile

| Lệnh | Bắt buộc thực hiện |
|---|---|
| `make help` | Liệt kê lệnh, điều kiện, đường dẫn log chính, lệnh nào dọn build |
| `make doctor` | Kiểm tra FE như hiện tại. Thêm `make doctor-pd` để kiểm tra LEF, RC, deck, stream-out, LVS, tool PD |
| `make check` | Kiểm tra khóa FE như cũ. Báo riêng điều kiện release và PD thay đổi |
| `make test`, `make wave`, `make fe`, `make ppa` | Giữ nguyên phạm vi Clean FE12. `ppa` chạy DV, formal giới hạn, FE12 và power. Không thêm PD vào `ppa` |
| `make coverage` | Một run sạch, build mô phỏng có instrumentation và 40 ca, xuất coverage đã phân loại |
| `make lec` | Một run sạch, tạo netlist FE12 của lần này và chứng minh equivalence với RTL |
| `make verify-fe` | Một run sạch, toàn bộ kiểm tra dùng cho release. Dùng được trên working tree đang phát triển, không xuất gói chính thức |
| `make release VERSION=fe-v1.0.0` | Chạy lại chuỗi verify-fe đúng một lần, yêu cầu nguồn FE truy vết được và policy đã duyệt, đóng gói khi mọi điều kiện bắt buộc đạt |
| `make floorplan` | Nhập release, floorplan ban đầu, kiểm tra hình học |
| `make pdn` | Nhập release và chạy đến mạng nguồn, kiểm tra kết nối |
| `make placement` | Nhập release và chạy đến detailed placement, kiểm tra legality, timing và congestion |
| `make cts` | Chạy đến sau sửa timing post-CTS và STA tương ứng |
| `make grt` | Chạy đến global route, sửa antenna/timing được bật, xuất congestion và STA |
| `make routing` | Chạy qua detailed route và các kiểm tra hậu routing, xuất wirelength và vias |
| `make signoff`, `make pd` | Chạy nguyên chuỗi vật lý từ netlist đã phát hành đến kiểm tra cuối. Dùng chung code, không chạy hai lần |
| `make clean` | Chỉ xóa output sinh tự động của worktree đang dùng. Không xóa release, PDK, image, source, worktree khác |

Lệnh PD nhận `FE_RELEASE=/đường/dẫn/tới/gói`. Dùng biến môi trường để truyền một lần cho nhiều lệnh. Thiếu biến thì dừng trước khi dọn build, in cú pháp cụ thể. Không tự suy ra release từ mtime. Cho phép `JOBS=4`. Từ chối nhiều mục tiêu cùng ghi build trong một lần make, kể cả `make -j clean ppa`. Không chạy các target dọn output song song.

### 3.2. Một lần chạy chỉ dọn một lần

Giữ `scripts/run.py` làm điểm vào duy nhất. Tách hàm thực hiện từng phase khỏi bước clean. Không viết `release: ppa coverage lec` vì từng target hiện có thể xóa kết quả của target trước. Không gọi lại make lồng nhau trong lúc giữ lock.

```text
parse_args → kiểm tra target và input → khóa theo realpath worktree
  → kiểm tra an toàn đường dẫn và release đầu vào
  → clean đúng một lần → tạo build/run.log → chụp identity
  → chạy các phase trong cùng context → kiểm tra identity sau từng phase
  → tổng hợp điều kiện và ghi trạng thái cuối
  → chỉ publish khi đủ bằng chứng → nhả khóa ở mọi đường thoát
```

- Duy trì khóa liên tiến trình theo worktree, kể cả `clean`. Không để một process dọn run đang hoạt động. Trước xóa phải kiểm tra tất cả path đích, symlink, tracked file, mount, path PDK và release. Không xóa file ngoài root theo biến môi trường tùy ý.
- `build/run.log` có branch, commit, dirty flag, source hash, policy hash, tool digest, PDK, SDC, lệnh, seed, thời gian UTC, trạng thái và đường dẫn log từng phase. Đường dẫn lưu tương đối. Kết thúc có duy nhất một quyết định cuối. Nếu bị kill giữa chừng, RUNNING chưa hoàn tất không đủ để cấp release.
- Bổ sung `pd/` vào hash đầu vào PD. Tách hash thiết kế FE, hash bộ kiểm tra và hash cấu hình PD để thêm code vật lý không làm mất nhận dạng netlist đã freeze. Băm cả nội dung file chưa track có tham gia chạy. Không băm build, cache, release hay file tạm. Đổi branch hoặc sửa input giữa run phải dừng và vô hiệu hóa kết quả.
- Nguồn chạy qua snapshot chỉ đọc. Mount riêng vùng output. Giữ cache PDK bên ngoài theo quy ước hiện hành. Kiểm tra digest đúng cho Docker classic và containerd. Không fake ID, không cài shim toàn hệ thống.
- Mỗi lệnh PD mặc định chạy từ netlist FE sạch tới mốc yêu cầu. Chấp nhận tốn thời gian chạy lại để tránh tái sử dụng trạng thái sai. Trong cùng run có thể truyền state thật giữa các step. Không tự resume output cũ.

### 3.3. Đường dẫn chuẩn

| Đường dẫn | Nội dung |
|---|---|
| `build/run.log` | File đầu tiên để biết chạy gì, lỗi ở đâu |
| `build/dv/` | Lint, compile, ALU, memory, regress.log và cases như hiện tại |
| `build/formal/` | protocol.log, bằng chứng proof, counterexample nếu có |
| `build/coverage/` | summary.rpt, holes.rpt, functional.rpt và dữ liệu gốc |
| `build/lec/` | summary.rpt, proof log, danh sách điểm chưa chứng minh, witness |
| `build/fe/` | Giữ nguyên 01…12, ports/, criteria.rpt. Thêm checks/ nếu cần STA bổ sung |
| `build/power/` | summary.rpt, gate log, VCD cùng netlist |
| `build/acceptance.rpt` | Một dòng mỗi tiêu chí gồm actual, unit, giới hạn, corner, trạng thái, file bằng chứng |
| `build/pd/` | Một run OpenLane vật lý duy nhất, log, report, final views và `criteria.rpt` ngay tại đây |
| `release/<version>/` | Chỉ xuất khi có lệnh release rõ ràng. Gói đóng băng, ngoài build và được ignore bởi Git |

Chỉ tạo thư mục đã sử dụng. Một PD run độc lập không để lại cây DV/FE của lần chạy trước. Tránh nhân bản output thành `build/pd/.../runs/pd/...`. Dùng mapping volume tương tự `tools/ol.py` để công cụ ghi trực tiếp dưới `build/pd/`. Giữ các file kỹ thuật gốc cần cho truy vết. Không copy netlist/STA ra nhiều nơi trong build chỉ để dễ nhìn.

## 4. Phần A — Kiểm chứng Front-end

### 4.1. Tổ chức thay đổi

Ưu tiên bổ sung `scripts/coverage.py`, `scripts/lec.py`, `scripts/acceptance.py`, `scripts/release.py`, `syn/release_checks.tcl` và `spec/release_policy.json`. Chỉ tạo khi có chức năng chạy được. Dùng lại `fe.py` để đọc raw metrics và `activity.py` để đo power. Tránh chỉnh các file được hash trong `spec/fe.lock.json`. Nếu thực sự cần đổi file khóa, ghi diff, chứng minh điều kiện đo giữ nguyên và tạo phiên bản policy có thể kiểm toán. Không tự tính lại hash để bỏ qua sai lệch.

### 4.2. DV và coverage

1. Giữ nguyên 40 ca và test ALU, registered slave, reset. Đọc danh sách TESTS/MODES trong `scripts/regress.py`. Duy trì smoke, directed, hazards, boundary, offsets, alu, mixed seed 1/42/72953, reset. Latency zero, one, random 0…8 và long 31. Không tính ca reset vào benchmark hiệu năng.
2. Build Verilator với coverage phù hợp phiên bản thực tế. Kiểm tra `verilator --version`, `verilator_coverage --help`. Driver C++ phải ghi dữ liệu trước khi thoát. Mỗi case có đường dẫn riêng, xóa số liệu cũ trước khi chạy, merge sau khi đủ case. Tránh ghi đè một coverage.dat chung. Chạy assertion như DV chuẩn. Đối chiếu retire trace giữa build thường và build có coverage.
3. Chỉ tính DUT theo file list. Tách testbench, assertion, compiler-generated logic và PDK. Báo từng loại điểm công cụ hỗ trợ. Không đổi tên coverage gộp thành branch coverage độc lập. Báo line, branch nếu có, expression và toggle theo module, toàn lõi, điểm hit/tổng, điểm chưa hit. Toggle cần nêu có phân biệt cả hai hướng không. Ghi rõ nhánh preprocessor nào được instrument.
4. Dùng monitor giao dịch, trạng thái kiến trúc và scoreboard để đếm functional coverage thực. Mỗi bin phải có điều kiện hit, số lần, case/seed đầu tiên và đường dẫn trace. Không suy coverage từ tên test. Chưa có bin thì bổ sung test directed riêng, không đổi workload tính PPA.
5. Với mỗi lỗ coverage, phân loại thiếu kích thích, logic không thể tới, hằng số cấu hình, hoặc vấn đề tool. Báo cả số raw và sau loại trừ. Waiver cần ID, phạm vi, lý do, bằng chứng, người duyệt và giới hạn phiên bản. Không tự cấp waiver. Không tự thêm pragma tắt coverage vào RTL.

| Nhóm functional coverage bắt buộc | Sự kiện phải quan sát |
|---|---|
| ISA | 10 lệnh hợp lệ và 6 mã dành riêng, reserved không ghi RF hoặc DMEM |
| RF và số học | Ghi/đọc r0 và r7, rd trùng nguồn, RAW liên tiếp, wrap cộng/trừ, SLT khác dấu, bằng nhau, 0x7F và 0x80 |
| PC | PC+2 quấn, J tới 0xFF, byte cao lấy từ 0x00, BEQ taken và not taken, đích +2 trùng fall-through |
| Immediate | I/S có âm, 0, dương, biên −32/+31, địa chỉ wrap; xác nhận bài offsets đủ 64 giá trị |
| Memory | LB→ALU, LB→SB, SB→LB, hai giao dịch liên tiếp, chờ cả hai loại cổng, payload ổn định, mỗi store đúng một lần |
| Điều khiển IF/X | Empty, fill, retire kèm refill, retire khi IF stall, X giữ vì DMEM stall, redirect không commit đường sai |
| Reset | Hủy IF, LB, SB đang chờ, reset sau store đã commit, khởi động lại PC và RF |
| Cross coverage | Load/store × zero/one/random/long, BEQ × hướng × IF sẵn sàng/chờ khi có yêu cầu hợp lệ, reset × loại giao dịch |

Không đặt bin bất khả thi như IMEM và DMEM cùng fire. Viết assertion cấm trường hợp đó. Với pipeline, đánh giá chuyển trạng thái theo valid/stall/redirect. Không ép dùng FSM 11 trạng thái của kiến trúc khác.

### 4.3. Formal và kiểm tra tương đương

- Giữ SAT 12 bước hiện có, tách khỏi 12 bước OpenLane. Ghi solver, depth, assumptions, assertion và kết quả từng thuộc tính. Với induction hoặc proof vô hạn, ghi rõ loại proof đã thực sự hoàn tất. Thêm cover witness để tránh chứng minh rỗng do assumption quá chặt.
- Kiểm tra ổn định payload trong wait, write duy nhất tại fire, không ghi khi reset, không commit lặp, PC/IR đúng khi refill, redirect, xung đột hai bus và không có tác động của slot invalid. Với tiến triển, công bố giả định memory cuối cùng trả ready. Safety không được giả định ready luôn bằng 1.
- LEC so sánh **RTL pipeline hiện tại với chính mapped netlist bước 06**. Giữ file hash của netlist, RTL, macro, model cell, command và log. Ưu tiên EQY nếu khả dụng, hoặc Yosys với proof tương đương đủ mạnh. Kiểm tra khả năng bằng help công cụ đã cài. Không xem bước EQY cuối Classic là bằng chứng FE nếu bước đó chưa chạy.
- Đối chiếu RTL hành vi với đường SCL dùng cell, rồi đường SCL với netlist, hoặc chứng minh trực tiếp hành vi đến netlist với mapping đầy đủ. Không để unresolved cell, black box có ảnh hưởng chức năng hoặc hai phía dùng cùng file do nhầm đường dẫn. Kiểm tra DFF, asynchronous reset, mux, buffer, AOI/NAND và power pins theo model chức năng đúng thư viện.
- Đồng nhất cạnh clock, reset và validity. Nếu payload idle là don't-care, ghi từng điều kiện được phép mask theo spec. Luôn so valid, we và hiệu ứng kiến trúc. Bảo vệ trạng thái chưa khởi tạo bằng invariant, không giả định chúng giống nhau tùy tiện. Mô tả giới hạn nếu chuyển async2sync.
- Không chấp nhận proof chỉ so tên net, gate replay 5 chương trình, BMC hữu hạn hoặc induction yếu thiếu chứng minh khởi tạo như chứng minh toàn phần. Dùng `equiv_status -assert` nếu dùng luồng Yosys phù hợp, đồng thời đếm số điểm dự kiến, proven, unmatched, unproven, excluded và xác minh đầu ra được phủ. 0 điểm so sánh là lỗi.
- Negative test bắt buộc trên bản sao tạm. Đảo một bit đầu ra có thể quan sát hoặc sửa enable ghi. Phép kiểm tra phải thất bại vì khác chức năng, không phải vì lỗi parse. Giữ witness hoặc log đối chứng, hủy bản sao, xác nhận hash nguồn gốc không đổi.

### 4.4. STA, electrical và tính đầy đủ của constraints

Giữ FE12 dừng tại `OpenROAD.STAPrePNR`. Chạy các truy vấn bổ sung bằng OpenSTA trên bản netlist chỉ đọc, ngoài chuỗi 12 step. Có thể dùng `syn/ports.tcl` làm mẫu. Kiểm tra đơn vị trước khi parse. Không lấy chữ PASS trong log làm tiêu chí duy nhất.

| Nội dung | Bằng chứng và cách quyết định |
|---|---|
| Đầu vào | Clock clk_i 10 ns, uncertainty 0,25 ns, transition 0,15 ns, input và output min/max 2 ns, reset 2 ns, tải 0,033442 pF, driver inv_2. Rà dấu output delay min theo receiver hold và skew, giữ nguyên thí nghiệm FE khi chưa có timing contract mới |
| Tính đầy đủ | `check_setup -verbose`, clock, input delay, output constraints, unconstrained endpoints, combinational loops. Liệt kê từng port và từng bit bus. Báo số endpoint kiểm tra thực tế. Report trống phải được giải thích |
| Cấu trúc | Zero lint error/warning ngoài ngoại lệ được duyệt, latch ngoài ý muốn, cell chưa map, multiple drivers, undriven logic có ảnh hưởng, loop, black box ngoài phạm vi đã khai báo |
| Timing | Max và min tại SS, TT, FF. Ghi worst slack có dấu, TNS, violation count, startpoint, endpoint, start/end clock, cell delay, net delay nếu có, arrival, required, uncertainty và slack |
| Path groups | Reg→Reg, In→Reg, Reg→Out, In→Out, async reset. Ghi 10 đường xấu nhất mỗi nhóm có tồn tại, ưu tiên endpoint khác nhau. Không ép nhóm không có đường hợp lệ phải có mẫu |
| Giao tiếp | Đánh giá ready, valid, address, read/write data, we ở min/max. Soát đường tổ hợp từ RF qua cộng địa chỉ DMEM, đường BEQ→IMEM valid và ready→enable. Không cộng hai slack để kết luận timing của cả RAM |
| Reset | Recovery, removal, min pulse width và reset fanout tại ba PVT. Xác nhận số chân async có arc tương ứng. Ghi kết quả theo loại kiểm tra, không suy từ setup/hold dữ liệu |
| Điện | Max slew 0,75 ns, max capacitance 0,20 pF, fanout 10 theo SDC. Kiểm tra cả ràng buộc library nếu nghiêm hơn. Báo net/pin tệ nhất, giá trị và giới hạn |
| Clock/reset domains | Xác nhận chỉ một clock thật, không dùng valid làm clock, không gated clock tự tạo. Rà miền reset, đường nhả reset, đầu vào bất đồng bộ. Nếu không có CDC nội bộ, ghi bản kiểm kê và lý do. Giao tiếp khác miền cần bridge ngoài IP |

Tách kết quả `MET`, `VIOLATED`, `NO_PATH`, `UNSUPPORTED` và `MISSING`. Không quy NO_PATH thành PASS khi có endpoint phải được kiểm tra. Một số arc cần công cụ hoặc mô hình khác. Nếu không kiểm được, ghi thiếu bằng chứng, tác động và việc cần bổ sung. Báo setup slack dương bằng WS, giữ nguyên WNS do tool xuất nếu có. Không biến slack thành Fmax đảm bảo của silicon.

### 4.5. PPA và policy release

`spec/targets.json` hiện kiểm tra timing cơ bản và chưa đặt ngân sách area/power. Giữ nguyên để các bài FE12 trước sau so được. Tạo profile riêng có version, đơn vị, cách gộp, ngưỡng, loại bắt buộc/cảnh báo, tình trạng phê duyệt và hash. Khóa giá trị trước khi chạy đánh giá. Các ngưỡng dưới đây là **đề xuất nội bộ cho RV8bit**, đã có tham khảo kết quả cũ. Không quảng bá là chuẩn chung hoặc mục tiêu đặt trước khi thiết kế.

| Tiêu chí | Quy tắc đề xuất cho FE release |
|---|---|
| DV/functional | Tất cả ca bắt buộc đạt, không mismatch, không timeout, mỗi bin bắt buộc có hit hoặc ngoại lệ được duyệt |
| Code coverage | Khởi điểm xem xét line ≥ 95%, branch ≥ 90% khi đo được, toggle ≥ 90%. Ghi rõ tập điểm và định nghĩa từng tool. Rà 100% điểm chưa phủ liên quan chức năng. Chỉ buộc ngưỡng khi policy được chốt |
| LEC và formal | 0 điểm tương đương bắt buộc còn mở, negative control thất bại đúng nguyên nhân, protocol SAT 12 bước đạt. Ghi rõ các chứng minh mở rộng còn giới hạn |
| Timing | Min setup WS ≥ +2,0 ns cho cả ba PVT. Hold WS ≥ 0,0 ns và cảnh báo khi dưới +0,10 ns. TNS = 0 và số vi phạm bằng 0 cho cả setup và hold |
| Electrical và cấu trúc | Không vi phạm cap/slew/fanout hoặc lỗi cấu trúc. Reset, pulse width và constraints đầy đủ theo phạm vi đã duyệt |
| Area | Tổng diện tích standard cell sau mapping ≤ 7.613,24 µm². Kiểm kê Liberty và Yosys khớp theo sai số parser hiện có |
| Performance | Tổng cycles / tổng retire ≤ 1,50 trên mixed zero-wait, seed 1, 42, 72953, mỗi seed đúng 1.000 lệnh |
| Power | TT, 25 °C, 1,80 V, 100 MHz, công suất gộp theo thời gian ≤ 0,8307 mW |
| Energy | Tổng năng lượng chia tổng retire trên cùng ba bài ≤ 17,16 pJ/lệnh |
| Tích hợp | Chốt danh sách chân, reset, budget bộ nhớ, source/sink timing, single power domain và phạm vi DFT |

Tại 10 ns, với bài i có Cᵢ chu kỳ, Nᵢ lệnh, Pᵢ mW, tính `CPI = ΣCᵢ / ΣNᵢ`, `P = Σ(Pᵢ Cᵢ) / ΣCᵢ` và `E = 10 × Σ(Pᵢ Cᵢ) / ΣNᵢ` pJ/lệnh. Không lấy trung bình cộng mW giữa các bài khác độ dài. ALU và smoke dùng kiểm tra riêng. So sánh bằng số chưa làm tròn. Thử sai đơn vị W/mW/µW và ns/ps. Không dùng power mặc định bước 12 thay cho VCD.

Giữ 5 gate replay, kiểm tra registered slave, số chu kỳ, vector, bus, số chân annotate và tổng internal + switching + leakage. Đọc pin count thực, không chốt số 2.400 cho mọi netlist. Đo hoạt động ngoài benchmark như idle, stall dài hoặc branch-heavy trong bộ riêng nếu có, không thay đổi định nghĩa mixed. Power này chưa gồm memory ngoài, clock tree, RC và glitch từ SDF.

### 4.6. Quyết định nghiệm thu

Dùng `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, `WAIVED` và `N/A`. Mỗi dòng trong acceptance.rpt phải có ID, measured value, unit, limit, trạng thái, nguồn gốc và lý do. Có thể dùng JSON cùng schema cho automation nếu thực sự cần. Không sinh HTML.

- `FAIL` khi có số đo hoặc phản ví dụ vi phạm. `BLOCKED` khi thiếu tool, model, bằng chứng hoặc điều kiện duyệt. `N/A` phải có căn cứ kỹ thuật. `WAIVED` chỉ hợp lệ với ngoại lệ đã phê duyệt rõ ràng, không áp dụng cho sai chức năng, netlist khác, thiếu proof bắt buộc hoặc vi phạm timing bắt buộc.
- Có thể chạy verify-fe đầy đủ với policy DRAFT để chủ dự án xem. Báo kết quả kỹ thuật và trạng thái phê duyệt riêng. Không tự đặt tên người duyệt, ngày duyệt hay chữ ký. Các ngưỡng tùy chọn chưa chốt được để ở mức cảnh báo. Nếu cần chuẩn bị trước khi duyệt, cho phép thư mục `build/candidate/` ghi rõ UNRELEASED, không cấp tag hay coi là đầu vào PD chính thức.
- Khi gặp một gate lỗi, giữ bằng chứng và tiếp tục các phép kiểm tra độc lập có đầu vào hợp lệ. Chặn các bước phụ thuộc và trả nonzero. Thí dụ nếu timing trượt nhưng netlist hợp lệ, vẫn chạy power và LEC. Nếu LEC không tương đương thì không release.
- Chọn profile học thuật IP không scan nếu chủ dự án chấp nhận. Ghi `DFT/ATPG chưa thực hiện` và tác động lên khả năng kiểm thử. Không tự bổ sung scan hoặc test clock. Nếu đổi yêu cầu DFT sau này phải xem xét lại netlist, STA, LEC và PD.

## 5. Bàn giao FE bất biến

### 5.1. Quy trình publish

1. Trước khi chạy, kiểm tra version an toàn, không chứa dấu phân cách đường dẫn hoặc `..`. Từ chối version đã tồn tại. Phân biệt tag Git và tên gói. Gói chính thức phải truy vết tới commit có toàn bộ đầu vào FE. Nếu còn file FE chưa commit, chạy verify-fe/candidate và báo rõ cần chốt nguồn. Không tự commit.
2. Tạo gói ở staging tạm cùng filesystem, ngoài build, chỉ từ danh sách file cho phép. Tất cả report và netlist phải thuộc cùng run. Chặn symlink thoát root, file rỗng khi cần dữ liệu, path tuyệt đối và path traversal. Không copy lại output tồn tại từ nhánh khác.
3. Ghi manifest phiên bản và SHA-256 cho từng file, đường dẫn tương đối theo thứ tự ổn định. File checksum tự loại chính nó. Hash toàn gói hoặc manifest giữ ở nơi tham chiếu tin cậy bên ngoài gói. Đọc lại sau đóng gói và thử xác minh khi chuyển sang thư mục khác. Hash phát hiện thay đổi, không thay chữ ký xác thực nguồn.
4. Sau khi verify thành công, publish nguyên tử vào `release/<version>/`, không ghi đè, không trộn bản cũ. Hủy staging của chính run nếu lỗi. Trong repo chỉ track mã, cấu hình và spec. Release được bảo toàn qua clean và có thể chuyển ra kho artifact được phép. Không tự upload.
5. Báo phiên bản đề xuất, commit, hash và lệnh xác minh. Chủ dự án quyết định tạo annotated tag và nhánh PD. Nếu dùng worktree mới, truyền đường dẫn tuyệt đối tới gói FE vì file ignored không tự xuất hiện ở worktree mới.

### 5.2. Thành phần tối thiểu

| Thành phần | Nội dung cần bàn giao |
|---|---|
| `RELEASE.md` | Phạm vi, top, version, commit, người/phạm vi duyệt nếu có, trạng thái từng gate, giới hạn, hướng dẫn verify, các rủi ro còn lại |
| `manifest.json`, `SHA256SUMS` | Schema, hash input và từng artifact, tool/PDK/library, thời điểm, workload, cấu hình resolved đã xử lý tính di động |
| `rtl/`, `flist/`, `spec/` | Chỉ nguồn thiết kế của release, thứ tự, define, ISA, protocol và policy |
| `netlist/riscv_mini.nl.v` | File mapped gốc từ `build/fe/06-yosys-synthesis/riscv_mini.nl.v`. Không chỉnh tên hoặc nội dung sau LEC |
| `constraints/`, `config/` | SDC chuẩn, OpenLane config, FE lock, tham số kiểm chứng, version tool và checksum thư viện. Phân biệt đường dẫn container với đường dẫn host |
| `handoff/` | State di động hoặc mô tả tạo state tối thiểu, header JSON nếu bước sau cần, netlist hash, top ports, power pins, hướng dẫn mount |
| `evidence/` | acceptance.rpt, run.log, DV, SAT, coverage và holes, LEC, synth stat/check, max/min, timing và điện từng PVT, reset, I/O, power, waiver có thật |

Không gói Docker image, PDK, binary host, repo .git, file của baseline, báo cáo từ nhiều lần chạy hay file tạm. Nếu không kèm VCD lớn, lưu hash, công cụ, seed và cách tạo lại. Đảm bảo đủ thông tin để đọc gói ở máy khác mà không phụ thuộc build cũ.

## 6. Phần B — Thêm PD vào cùng repo

### 6.1. Phạm vi file và ranh giới

Khởi đầu với `pd/config.json`, `pd/policy.json`, `pd/scripts/`, `doc/physical_design.md` và adapter cho Makefile. Chỉ thêm `pd/floorplan/`, `pd/power/`, `pd/placement/`, `pd/cts/`, `pd/routing/`, `pd/signoff/` khi có Tcl, pin order, deck hoặc cấu hình thật. Không tạo một bản sao RTL hay Makefile thứ hai. Tách biến vật lý khỏi profile FE. Mỗi cấu hình ghi đơn vị, mặc định, nguồn và điều kiện override.

Chỉ định rõ top, variant thư viện, net VDD/VSS và pin nguồn thực tế bằng cách đọc LEF/PDK và netlist. Xác nhận macro LEF, tech LEF, tracks, site, routing layers, via rules, GDS cell, extraction rules, Liberty từng PVT, DRC/LVS deck và SPICE/CDL tham chiếu. Không giả định cache tối thiểu để chạy FE đã có đủ view PD. Gặp thiếu, tải đúng thành phần theo revision với checksum ở cache ngoài, không đổi PDK để chạy cho qua.

### 6.2. Nhập netlist trực tiếp

Đây là điều kiện quyết định khả năng bàn giao. Trong OpenLane 2.3.10 đã đối chiếu, Classic đặt `OpenROAD.Floorplan` sau `OpenROAD.STAPrePNR`. Floorplan nhận DesignFormat.NETLIST. CLI có `--with-initial-state`, `--from` và `--to`. Kiểm tra lại bằng đúng image đã khóa trên máy đích. Không lấy chỉ số thư mục 13 làm tên step.

1. Xác minh version, trạng thái release, manifest, hash của mapped netlist, SDC, header, top module và PDK trước khi dọn build. Chỉ mount release và PDK read-only. Chỉ output được ghi. Từ chối gói nằm dưới build.
2. Đọc state_out.json bước 12 khi chuẩn bị handoff. File cũ có đường dẫn tuyệt đối kiểu `/work/openlane/runs/fe/06-yosys-synthesis/...`, trường `sdc` có thể null. Không đưa nguyên xi state đó qua checkout khác. Dùng API State hoặc JSON đúng schema để dựng state di động. Trỏ `nl` tới netlist được mount, thêm `json_h` và views cần thiết đã xác minh. Nạp PNR_SDC_FILE và SIGNOFF_SDC_FILE từ SDC release ở config resolved. Kiểm tra toàn bộ path không null bên trong container. Không mang sang ODB/DEF/SPEF cũ hay metrics giả.
3. Nếu bước dùng metric tiền nhiệm, chuyển đúng trường thật có provenance. Không lấy SDF FE thay cho ký sinh sau route. Đọc công cụ để xử lý input bắt buộc như VERILOG_FILES nếu có, dùng file đã freeze, kiểm tra không có bước synth mới.
4. Tạo snapshot và mount tương tự `tools/ol.py`. Bên trong container, dùng cấu hình riêng cho PD. Ví dụ sau chỉ mô tả cách kết nối CLI, cần test thực với đường dẫn và state đã chuẩn bị.

```bash
openlane --manual-pdk --pdk-root /sky-pdk --pdk sky130A \
  --scl sky130_fd_sc_hd --flow Classic --run-tag pd \
  --with-initial-state /work/input/state.json \
  --from OpenROAD.Floorplan --to OpenROAD.Floorplan \
  /work/openlane/config.json
```

5. Với run đầy đủ, bỏ điểm dừng sớm. Xác minh log, state_in bước vật lý đầu và file đã resolve. Netlist phải cùng SHA-256 với netlist đã LEC. Không có Yosys.Synthesis chạy lại. Một số dòng Skipping step có thể hợp lệ. Xác minh thực thi qua trạng thái và artifact. CLI không đáp ứng thì dùng custom sequential flow từ phần sau FE12 của đúng phiên bản, test lại. Không fallback âm thầm về chạy toàn bộ từ RTL.
6. Sau nhập, so danh sách cổng, số instance hợp lệ, cell library, clock, PVT, timing cơ sở và connectivity trước mọi thay đổi vật lý. Ghi delta có giải thích khi chèn buffer, resize, tap, filler, diode hay CTS. Không đòi netlist sau PD giữ nguyên hash. Đòi bằng chứng logic tương đương cho netlist chức năng cuối.

**Bài thử quan trọng** — Di chuyển bản sao gói đã xác minh sang đường dẫn mới, làm sạch build, chạy floorplan không phụ thuộc file tạm FE. Thay một byte netlist trên bản sao thứ hai, kiểm tra dừng trước PD. Nếu chưa có release đủ điều kiện, chỉ test adapter trên fixture tạm có nhãn thử nghiệm, không dùng để công bố kết quả chính thức.

### 6.3. Ánh xạ mốc lệnh sang Classic

Dùng tên ID thực của flow resolved. Một số step lặp, đặc biệt `OpenROAD.STAMidPNR` và `OpenROAD.CheckAntennas`. Xác định đúng lần xuất hiện theo thứ tự sau phase tương ứng bằng API hoặc danh sách step có ID duy nhất của bản đang chạy. Kiểm tra step thật sự có bật. Không dùng chuỗi mơ hồ hoặc đoán hậu tố. Không dừng ở một checker mà bỏ qua lỗi deferred.

| Mốc | Ranh giới cần đạt | Bằng chứng |
|---|---|---|
| floorplan | OpenROAD.Floorplan | ODB/DEF, die, core, rows, site, utilization |
| pdn | Sau GeneratePDN và xử lý obstruction tương ứng | Power connectivity và phân bố strap, kiểm tra độc lập nếu checker nằm muộn hơn |
| placement | Sau DetailedPlacement, có IO placement và xử lý sau GPL | Legality, density, HPWL, STA ước tính tại đúng mốc |
| cts | Sau CTS và ResizerTimingPostCTS, lấy STA sau repair | Clock propagated, sinks, skew, insertion, hold và setup |
| grt | Sau GlobalRouting và các bước sửa được bật trước DetailedRouting | Overflow, congestion, guides, antenna và STA RC ước tính |
| routing | Sau DetailedRouting, CheckAntennas, TrDRC, disconnected pins, wirelength và FillInsertion | Routed DEF/ODB, vias, chiều dài, DRC router |
| signoff / pd | RCX, STAPostPNR, các kiểm tra nguồn và vật lý, stream-out, kiểm tra cuối | SPEF, netlist cuối, timing, GDS, LEF, DRC/LVS, bảng kết luận |

Nếu STA trong flow nằm trước bước vừa sửa netlist, chạy truy vấn bổ sung read-only trên ODB đúng mốc. Không lấy report trước repair gắn nhãn sau repair. Nếu một bước không tạo report cần thiết, bổ sung Tcl dùng đúng tool để đo rồi ghi `.rpt`. Không vẽ số liệu thay thế.

## 7. Hướng dẫn tối ưu và tiêu chí từng công đoạn

### 7.1. Floorplan và pin

- Lấy A_cell từ release thực tế. Ước tính ban đầu `A_core = A_cell / (U/100)`. Với r = H/W, `W = sqrt(A_core/r)`, `H = r × W`. Sau snap site/row phải đọc diện tích thật từ DEF/ODB. Báo riêng diện tích die và core. Không xem core utilization là tỷ lệ lấp đầy sau routing.
- Cấu hình gốc có FP_CORE_UTIL 45, FP_PDN_VPITCH và FP_PDN_HPITCH đều 30. Dùng 45% và aspect ratio 1 cho lần đầu nếu hợp lệ. Với 7.567,26 µm², ước tính core 16.816 µm², cạnh 129,7 µm. Dự phòng diện tích cho CTS, buffer, diode và cell vật lý. Xem xét 30/40/50% khi có câu hỏi kỹ thuật cụ thể. Mỗi lần khảo sát dùng đúng một build.
- Khảo sát phân bố chân theo môi trường tích hợp. Gom IMEM address/valid và read data/ready, DMEM address/we/write data/valid và read data/ready. Đặt clk_i và rst_ni theo phương án tích hợp có đường vào thuận lợi. Kiểm tra bước dây, bus order, metal direction, khoảng cách tới góc và PDN, khả năng pin access. Không giả định pin đã đặt xong ở bước Floorplan đầu tiên.
- Lõi dùng standard cell. ALU, RF và controller không phải ba macro cố định. Trước khi tạo region, xác định còn bao nhiêu instance truy ngược được RTL sau flatten. Có thể lập bảng instance→nhóm từ tên hoặc mapping tổng hợp, ghi nhóm unknown và tỷ lệ nhận diện. Chỉ áp ràng buộc vị trí khi có bằng chứng giảm wirelength/congestion và không làm xấu timing.
- Kiểm tra die/core hợp lệ, đủ rows và tracks, không có master thiếu. Nếu lỗi thiếu không gian cho mạng nguồn, xem kích thước và pitch hợp lệ trước khi thay đổi utilization.

### 7.2. Power planning

Xác nhận net nguồn và ground, global connections, tên pin nguồn của standard cell, rails theo hàng, strap ngang/dọc, via stack, tap/endcap theo PDK. Báo layer, width, pitch, offset, số strap thực, via count, khoảng trống cho signal routing. Xác minh không short, không rail floating, không bỏ sót nguồn macro/cell. Kiểm tra các nguồn cấp giả định của block ở biên và tính nhất quán giữa PDN và mô hình IR drop.

Khi giảm pitch hoặc tăng width, đo đồng thời độ sụt áp và tài nguyên routing. Không tự quy định giá trị IR/EM an toàn nếu chưa có budget nguồn và giới hạn PDK. Không nhầm PDN continuity với phân tích IR hoặc EM.

### 7.3. Placement

Ghi before/after global và detailed placement. Theo dõi số cell, area theo loại, utilization, density, HPWL, estimated wirelength, utilization theo vùng, overflow khi có global route thử, displacement, số buffer và lượt resize. Xác minh không overlap, ngoài core, sai site hoặc unplaced cell bắt buộc. Báo riêng physical-only cells.

Phân nhóm 10 path setup và hold xấu nhất theo endpoint. Nếu delay chủ yếu do net dài, xem khoảng cách và congestion. Nếu do fanout, xem buffering và sizing. Nếu nhiều tầng logic, lập issue FE thay vì sửa RTL trong PD. Đo lại sau mỗi thay đổi. Nêu loại RC đã dùng và clock còn ideal hay propagated. Cho phép mốc trung gian có slack âm để tiếp tục repair, ghi OPEN và theo dõi tới post-route. Điều kiện cấu trúc hoặc dữ liệu không hợp lệ phải dừng ngay.

### 7.4. CTS

Xác định nguồn clock và sinks thực tế từ chân clock sequential cell. Không gắn reset vào cây clock. Ghi số sink dự kiến và được nối, buffer/inverter, mức cây nếu công cụ xuất được, insertion min/max, local skew cho cặp launch/capture, clock slew, cap, fanout, pulse width. So sánh trước CTS, sau CTS và sau repair. Đảm bảo STA dùng clock propagated và không tính trùng skew đã mô hình hóa trong uncertainty.

Đặc biệt kiểm tra FF hold từng dư khoảng 76 ps tại FE. Dùng min.rpt post-CTS để xem clock arrival hai đầu và data min. Ưu tiên repair bằng cell/buffer hợp lệ rồi kiểm tra lại setup, leakage, area, congestion và legality. Không thêm delay tùy tiện vào RTL. Kiểm tra lại recovery/removal của rst_ni.

### 7.5. Global và detailed routing

- Global route ghi overflow tổng/đỉnh, layer, hướng, demand/capacity, hotspot và nets đi vòng. Mục tiêu cuối là overflow bằng 0. Kiểm tra pin access, vị trí IO, blockage và PDN khi có hotspot. Tránh sửa nhiều biến cùng lúc.
- Detailed route ghi net chưa route, shorts, opens, số marker theo rule/layer, tổng độ dài dây, vias và antenna trước/sau sửa. Đọc raw report để phân biệt marker router và DRC trên GDS. Phân tích trade-off của diode, buffer hay detour lên cap, timing và power.
- Sau filler và bất kỳ ECO nào, xác minh legality, connectivity, nguồn và netlist mới. Các kết quả RCX/STA, DRC hoặc LVS của layout cũ phải được đánh dấu hết hiệu lực và tái chạy phần phụ thuộc.

### 7.6. Extraction, STA và power sau route

1. Xác nhận RC rules và SPEF đúng design, unit, corner và netlist. Liệt kê parasitic annotation coverage và net thiếu. Soát RC cùng clock tree. Tách các PVT và RC corner thực sự được phân tích. Không mặc định ba Liberty tạo đủ mọi tổ hợp RC.
2. Chạy STA post-route trên mọi corner bắt buộc đã cấu hình. Báo mỗi corner với WS và TNS setup/hold, số vi phạm, electrical, recovery/removal, pulse width, paths unconstrained và path groups. Xác minh không âm setup/hold, TNS bằng 0, không vi phạm yêu cầu đã chốt. Mốc +2 ns chỉ dành cho FE. Không buộc layout giữ đúng margin pre-PnR.
3. So sánh theo phase với cùng clock. Tách cell delay, net delay, skew, uncertainty và thay đổi endpoint. Nếu critical path đổi, so đường xấu nhất toàn thiết kế và theo dõi riêng đường cũ. Không quy chênh lệch toàn bộ cho RC khi cell và endpoint đã đổi.
4. Đo lại power trên netlist sau PD với cùng workload nếu model cho phép. Kiểm tra tên instance, clock tree, VCD annotation, thời lượng và libraries. Không tái dùng VCD mapped FE trên netlist đã đổi tên mà chưa chứng minh mapping. Báo internal, switching, leakage, clock contribution, phạm vi VCD và có/không SDF. Giữ riêng power mặc định của tool. Không gọi số ước tính là công suất đo silicon.
5. Với IR drop, khai báo nguồn cấp, điện áp danh định, vị trí nguồn, điện trở lưới, tải, corner và mô hình switching. Ghi drop lớn nhất theo V và %, vị trí cùng pin yếu. Nếu chỉ hỗ trợ static IR, ghi đúng phạm vi. EM chỉ được kết luận khi có giới hạn dòng theo layer/via và phép kiểm tra tương ứng. Congestion, density, IR drop và temperature là các đại lượng riêng. Không gọi bản đồ IR là bản đồ nhiệt.

### 7.7. Kiểm tra vật lý và đóng gói PD

| Hạng mục | Tiêu chí |
|---|---|
| GDS | Đúng top, layer map, đơn vị và cell references. Xác minh file đọc lại được. Kiểm tra XOR khi xuất hai bản và có hỗ trợ |
| DRC | Ghi công cụ, phiên bản, rule deck và marker theo nhóm. Mục tiêu 0 lỗi trên từng deck bắt buộc. Không suy PASS từ thiếu report |
| LVS | Dùng netlist layout trích xuất và reference schematic/netlist thích hợp có nguồn đúng. Ghi net/device mismatch, pin, kết luận match. Không dùng cùng nguồn cho hai phía |
| Antenna và kết nối | Không net bắt buộc bị đứt, không short/open, không vi phạm antenna chưa xử lý |
| Tương đương logic | So netlist chức năng cuối với netlist FE, giải thích mapping power pin, buffer, tie và physical-only cell. Đối chiếu không bỏ qua thay đổi logic |
| Integration views | GDS, LEF, netlist, SDC, DEF, ODB, SPEF và báo cáo. Kiểm tra pin name/direction/geometry, obstruction và nguồn. Chỉ đính kèm Liberty macro khi thực sự characterize và kiểm tra |
| Phạm vi | Ghi rõ các góc, deck, DFT, IR/EM và giới hạn chưa kiểm. Thiếu bài bắt buộc thì không phát hành chính thức |

`make pd` kết thúc với kết quả kỹ thuật trong build. Không tự publish GDS, không tự tạo tag hoặc gửi file ra ngoài. Nếu cần gói vật lý, thiết kế `make release-pd` chủ động, xác minh FE parent hash và toàn bộ bằng chứng như FE release. Phân biệt layout đã route, checks đã chạy, IP đủ view tích hợp và mức sẵn sàng sản xuất.

## 8. Cách làm việc và tiêu chí hoàn thành của agent

### 8.1. Trình tự triển khai

1. **Khảo sát và hồi quy gốc.** Xác nhận đúng checkout. Chạy make ppa nguyên trạng nếu tool sẵn có. Ghi nhận số liệu để so sánh trong phiên làm việc, không commit build. Chụp hash file bảo vệ.
2. **Điều phối và test nền.** Refactor tối thiểu, giữ API cũ, bổ sung khóa, kiểm tra path, fingerprint, policy parser và test. Chạy lại DV/FE12, so hash hoặc giải thích khác biệt bằng chứng.
3. **Đóng các khoảng trống FE.** Triển khai coverage, LEC, STA bổ sung, PPA gate và integration checklist. Chạy cả test dương và âm. Tạo acceptance.rpt. Chỉ cấp release khi đủ điều kiện.
4. **Xây dựng PD.** Khi chờ duyệt policy hoặc còn lỗi FE, vẫn triển khai adapter, doctor-pd, các target và unit test trên dữ liệu thử tách biệt. Không chạy PD chính thức từ gói chưa đủ điều kiện.
5. **Chạy thực.** Khi có release hợp lệ, xác minh import sạch, floorplan, PDN, placement, CTS, GRT, detailed routing, extraction, sign-off lần lượt. Nếu chạy cả chuỗi, kiểm tra điều kiện từng mốc trong cùng run. Giữ log đầu tiên gây lỗi. Tối ưu có kiểm soát trong phạm vi cấu hình vật lý, không thay RTL.
6. **Bàn giao.** Cập nhật README, make help, doc/frontend.md, doc/verification.md và doc/physical_design.md. Sửa mọi hướng dẫn cũ còn nhắc đường dẫn không tồn tại như ports.csv hoặc build/hs/Vtb. Nêu điều kiện, nguồn dữ liệu, đơn vị, lệnh, vị trí log và ý nghĩa exit code. CI dùng lại các target, giới hạn job nặng khi chạy thủ công. Không yêu cầu publish artifact bên ngoài khi chưa được cho phép.

### 8.2. Ma trận kiểm thử chống lỗi

Dùng temporary directory, mock và bản sao cục bộ cho negative test. Không chỉnh release thật. Test parser không thay thế kiểm thử end-to-end với EDA.

| Tình huống | Kết quả cần chứng minh |
|---|---|
| Chạy ppa hai lần, thêm file rác giả lập giữa hai lần | Một build, không còn file cũ, không có HTML, timestamp run, baseline hoặc latest |
| Chạy verify-fe hoặc release | Clean đúng một lần, FE12 synth đúng một lần, các phase có cùng nguồn và netlist hash |
| Chạy hai process ghi cùng worktree | Lệnh sau bị chặn trước khi dọn, worktree khác vẫn độc lập |
| Sửa RTL/SDC/policy giữa run, đổi branch hoặc trỏ build qua symlink | Dừng an toàn, không cấp release và không xóa ngoài phạm vi |
| Thiếu một PVT, thiếu state_out, step 13 lọt vào FE12, số NaN/Inf hoặc thiếu unit | FAIL/BLOCKED. Không lấy 0 làm mặc định |
| Tạo slack âm, cap vi phạm, area cao, CPI sai hoặc sai seed bằng fixture | Chỉ đúng tiêu chí lỗi và report liên quan. So giá trị chưa làm tròn |
| Thiếu coverage case, bin chưa hit, LEC 0 điểm, timeout hoặc mutation có thể quan sát | Không thể PASS nhầm |
| Run bị ngắt hoặc tool chết trước xuất log | Không tái dùng log cũ, không có gói chính thức dở dang |
| Chạy clean khi có release hợp lệ | Build mất, SHA-256 của release và PDK giữ nguyên |
| Release sai hash, thiếu view, trùng version hoặc bị thay bởi symlink | Từ chối an toàn, không đè gói cũ |
| PD bắt đầu từ worktree khác sau khi xóa build FE | Import đúng netlist, không synth lại, tạo ODB/DEF hợp lệ |
| CTS bị disable, không SPEF, DRC deck thiếu, LVS không match | Không có kết luận sign-off PASS |
| Chạy các mốc ngắn và chạy full | Dừng đúng step thực tế, không chạy routing trong floorplan, cùng policy và dữ liệu đầu vào |

### 8.3. Lệnh vận hành sau khi agent hoàn tất mã

Các lệnh bổ sung dưới đây là API yêu cầu triển khai. Không khẳng định chúng có sẵn ở Clean FE12. Dùng từ root dự án.

```bash
make check
make doctor
make verify-fe JOBS=4
cat build/acceptance.rpt
```

Sau khi chủ dự án chốt policy, xử lý mọi điểm còn mở và lưu phiên bản nguồn có thể truy vết, chạy lệnh release riêng.

```bash
make release VERSION=fe-v1.0.0 JOBS=4
export FE_RELEASE="$(realpath release/fe-v1.0.0)"
(cd "$FE_RELEASE" && sha256sum --check SHA256SUMS)
make doctor-pd
make floorplan JOBS=4
cat build/pd/criteria.rpt
```

Dừng để xem floorplan nếu đang học theo từng giai đoạn. Khi muốn chạy hết, dùng `make pd JOBS=4` với cùng biến FE_RELEASE. Không cần gọi mọi target ngắn trước. Mỗi lần chạy sẽ dọn output lần trước. Nếu muốn so hai lựa chọn, ghi các số cần thiết vào ghi chú bên ngoài build theo yêu cầu riêng. Không thêm lịch sử nội bộ.

### 8.4. Báo cáo cuối cùng cho chủ dự án

Trả lời bằng tiếng Việt trong chat. Không tạo thêm web, slide hoặc ZIP báo cáo tự động. Ghi từng phần đã triển khai, đã chạy, chưa xác minh và bị chặn. Cung cấp tên nhánh, commit, dirty flag, hash RTL trước/sau, tên gói và hash nếu có. Liệt kê thay đổi theo nhóm cùng lệnh ngắn để tái lập.

Bảng FE cần có DV, coverage và holes, proof scope, LEC, PVT xấu nhất, setup/hold, TNS, điện, area, CPI, power, energy, kết luận và đường dẫn chứng cứ. Bảng PD cần có mốc cuối đã chạy, hash netlist nhập, utilization thực, legality, congestion, CTS, wirelength, RCX, STA, DRC, LVS, antenna và phạm vi IR/EM. Mục không chạy ghi NOT_RUN kèm lý do. Nếu có lỗi, nêu lỗi đầu tiên có tính nguyên nhân, log, tác động và cách xử lý ưu tiên.

**Điều kiện kết thúc** — Phân biệt rõ đã triển khai script, chạy thành công một công đoạn, đạt điều kiện kỹ thuật và đã được phép phát hành. Không tuyên bố release bằng kết quả của lần chạy cũ. Không có quyền tự ký thay chủ dự án.

## 9. Tài liệu kỹ thuật để agent đối chiếu tại runtime

- Mã nguồn của đúng image OpenLane 2.3.10, đặc biệt `openlane/flows/classic.py`, `openlane/flows/cli.py`, `openlane/steps/openroad.py` và `openlane/state/`. Tra step gating, input/output format, step xuất hiện nhiều lần và cú pháp trước khi triển khai. Lấy resolved config của run làm bằng chứng.
- [OpenLane 2](https://github.com/efabless/openlane2), [OpenROAD](https://github.com/The-OpenROAD-Project/OpenROAD), [OpenSTA](https://github.com/The-OpenROAD-Project/OpenSTA), [Yosys](https://github.com/YosysHQ/yosys), [EQY](https://github.com/YosysHQ/eqy), [Verilator](https://github.com/verilator/verilator). Khi khác phiên bản, đối chiếu help và mã nguồn đúng binary đang chạy.
- Tệp `spec/`, `constraints/`, `flist/`, `openlane/`, `tools/ol.py` và các model tại PDK đã xác minh là căn cứ kỹ thuật trực tiếp của dự án. Không lấy số đo hoặc layout dự án khác làm bằng chứng cho RV8bit.
