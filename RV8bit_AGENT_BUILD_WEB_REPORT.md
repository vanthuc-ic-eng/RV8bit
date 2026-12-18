t # RV8bit — Chỉnh bảng số liệu tại chỗ trên web hiện có

Đây là yêu cầu thay thế toàn bộ hướng dẫn cũ. Hãy sửa trực tiếp bản web local, kiểm tra rồi dừng. **Giữ nguyên form hiện tại.** Chỉ chỉnh các bảng, cách mở nguồn và bổ sung ít ảnh. Rà soát nội dung theo trình tự dưới đây.

## Luồng thuyết trình cần giữ trong form cũ

Dùng lại nội dung đang có, rà đúng thứ tự dưới đây. Phần đã đúng thì để yên. Không lấy dự án trong ảnh mẫu làm nội dung. Bài chính là **baseline handshake → v0.1.0 pipeline → PD thủ công**. Kết quả v0.2.7 cũ nếu có thì giữ riêng với nhãn lịch sử, không đổi tên để dùng cho v0.1.0.

1. **Specs và ISA.** Đọc spec/isa.md, spec/protocol.md, RTL và SDC. Đủ độ rộng dữ liệu, lệnh, PC, RF, reset, clock, giao tiếp IMEM/DMEM, valid/ready và stall. Giữ bảng format từng trường bit và đủ opcode, toán hạng, immediate, tác động lên RF, memory và next PC theo thiết kế thật.
2. **Baseline.** Sơ đồ khối → FSM → bảng test simulation theo nhóm → wave tiêu biểu → bộ bảng frontend bên dưới. Chú thích ngắn cho thấy giao dịch nào hoàn tất ở cạnh nào.
3. **Điểm yếu và target.** Sau khi người xem thấy số baseline, đặt một bảng ngắn “Metric / Baseline / Target / Reason”. Chỉ ra corner và đường giới hạn, chỉ số điện hoặc CPI cần cải thiện theo dữ liệu. Đọc target từ spec/targets.json, tài liệu dự án và điều kiện đo. Tách ngưỡng dự thảo khỏi mục tiêu đã chọn. Không tự đặt mục tiêu theo kết quả mới. Để tác giả phân tích khi trình bày.
4. **v0.1.0.** Mở bằng sơ đồ khối pipeline và vài dòng giải thích thay đổi so với baseline. Sau đó FSM nếu có, bảng test simulation, waveform, cùng bộ bảng FE với baseline. Nêu vòng lặp sửa RTL → kiểm chứng → FE12 → so target. Cuối phần dùng bảng gọn “Metric / Baseline / Target / v0.1.0 / Status”. Chỉ so trực tiếp cùng điều kiện đo.
5. **Chốt và bàn giao.** Nêu mục tiêu nào đạt, đóng băng netlist, SDC và thông tin thư viện/corner nào để làm PD. Phân biệt tên thiết kế v0.1.0 với tên gói thực tế trong pd/run.sh và release/*/manifest.json. Nếu fe-criteria.rpt PASS nhưng acceptance.rpt BLOCKED, ghi rõ đạt mục tiêu FE12, dùng candidate cho bài thực hành PD, nghiệm thu đầy đủ còn mở. Không tự đổi trạng thái.
6. **Backend theo trình tự tác giả đã chạy.** Mỗi bước giữ hình phù hợp, một câu về lựa chọn và một bảng ngắn nếu có số. Đọc Tcl và log tương ứng, tránh mô tả flow chung chung.

### Bộ bảng frontend dùng cho CẢ HAI phiên bản

Tách thành các bảng thấp, cùng thứ tự và đơn vị. Đặt link nhỏ ngay dưới từng kết quả ở cả hai bản. Giữ bảng chính dễ đọc, có thể thu gọn các dòng chi tiết bằng details nếu quá dài.

| Bảng | Chỉ số cần đối chiếu |
|---|---|
| Simulation và DV | Test ALU, memory, regression, reset, hazard, stall theo test có thật. Số ca đạt/tổng, seed, wait mode, cycles, retired, CPI. Formal, coverage, LEC nếu có. |
| Điều kiện FE12 | Công nghệ, thư viện, tool, chiến lược synth, clock period/frequency, uncertainty, transition, I/O delay, load, PVT, ideal clock. Tóm tắt 12 bước từ doc/frontend.md, kết thúc ở STA pre-PnR. |
| Synthesis | Mapped cells, số FF, combinational/sequential, tổng cell area và area từng nhóm nếu có, unmapped cells, lỗi cấu trúc. |
| Timing theo corner | TT, SS, FF kèm nhiệt độ và điện áp thật. Setup và hold có WS, TNS, số vi phạm riêng. Critical path ghi startpoint, endpoint, loại check và delay có trong report. |
| Electrical | Max slew, capacitance, fanout theo corner, giới hạn, giá trị xấu nhất và số vi phạm khi có. |
| Power và hiệu năng | Theo workload, ghi activity, cycles, retired, CPI, internal/switching/leakage/total, năng lượng pJ/lệnh. Ghi rõ pre-PnR và phạm vi CPU. |

Nếu thiếu dữ liệu, giữ ô “—”, báo nguồn cần tìm cho tác giả. Không suy số từ bản khác. Chỉ tính CPI = cycles / retired và pJ/lệnh = mW × period(ns) × CPI khi có đủ đầu vào cùng run. Gắn link tới nguồn đầu vào.

### Thứ tự PD trong các mục sẵn có

- Floorplan và pin placement → die/core, utilization, rows, vị trí IMEM, DMEM, clock/reset.
- Tapcell và PDN → rails, straps, layer, pitch, VPWR/VGND.
- Global placement → phân nhóm RF, ALU_WB, CTL → detailed placement và kiểm tra hợp lệ → STA sau placement. Ghi vùng và số cell theo groups.tcl, placement.tcl và log. Đọc loại check bên trong report, kể cả recovery/removal.
- CTS → số sinks, buffers, depth, skew và slack sau CTS.
- Global routing → usage, overflow, wirelength ước lượng → detailed routing → chiều dài thực theo metal, vias và DRT violations.
- RC extraction → STA post-route → power, IR drop và heatmap có sẵn. Tách timing đạt khỏi các vi phạm slew/fanout còn tồn tại. Không suy GDS signoff từ DRT = 0.

## 1. Thay ảnh log bằng bảng HTML ngắn ngay chỗ cũ

Bạn đang đứng trong dự án CPU, dự kiến ở `/workspace/projects/RV8bit`. Tự tìm repo web `vanthuc-ic-eng.github.io` cạnh dự án hoặc trong workspace và thư mục người dùng. Xác nhận đúng repo bằng Git remote và `public/rv8bit-report/index.html`. Đọc HTML, CSS, JS và manifest ảnh hiện có. Chỉ sửa trong `public/rv8bit-report/`. Tôn trọng thay đổi local chưa commit.

- Giữ nguyên header, sidebar, kiểu mục lục, font, màu nền, chiều rộng, khoảng cách chung, các thẻ KPI, biểu đồ, ảnh kỹ thuật, zoom và 3D. Giữ nguyên đoạn văn và tiêu đề đã đúng. Chỉ di chuyển các khối nội dung cần thiết, bổ sung phần thiếu bằng kiểu mục cũ, giữ anchor. Không dựng lại web, không thêm dashboard, chế độ sửa/trình chiếu, watcher hay công cụ build.
- Tại mỗi ảnh chụp terminal, regression, Yosys, STA, power hoặc bảng kết quả EDA, thay đúng phần ảnh và nút phóng ảnh đó bằng bảng HTML. Giữ chú thích có ích, bỏ khung ảnh cao trống. Nếu cạnh đó đã có bảng cùng số liệu, tận dụng bảng cũ, tránh lặp. Không xóa file ảnh gốc trên đĩa.
- Chỉnh các bảng số liệu hiện có, đặc biệt timing, theo cùng kiểu dưới đây. Không thay đổi các bảng ISA, mô tả kiến trúc hoặc phần không liên quan.

**Kiểu bảng theo hai ảnh mẫu của tác giả**

Bảng phẳng, dùng nền và font sẵn có. Tiêu đề cột chữ nhỏ in hoa, màu xám, một đường ngang đậm bên dưới. Các hàng cách nhau bằng nét xám mảnh. Không kẻ dọc, không viền hộp, không bóng, không badge. Tên chỉ tiêu đậm vừa, số thẳng cột, giữ dấu và đơn vị. Chỉ tô xanh khi xác nhận đạt, đỏ khi vi phạm, còn lại dùng màu chữ thường. Dùng CSS có phạm vi riêng như `.rv8-results`, không sửa selector toàn trang. Mobile chỉ cuộn ngang bên trong bảng nếu cần.

| Vị trí | Cột gợi ý | Nội dung ngắn |
|---|---|---|
| DV | Test / Result / Notes | Kết quả, số lệnh, cycles hoặc seed nếu cần |
| Synthesis | Metric / Result / Notes | Mapped cells, cell area, số liệu chính của ảnh |
| Timing | Corner / Setup WS / Hold WS / TNS | Mỗi corner một hàng, ghi rõ loại TNS, giữ loại check thực |
| Power | Group / Power / Share | Thành phần và tổng nếu có |
| Kiểm tra điện và routing | Check / Result / Evidence | Giá trị, giới hạn hoặc nhận xét ngắn |

Mỗi bảng chỉ cần vài dòng đủ thay ảnh. Với bảng so sánh đang có thì giữ các cột và phiên bản gốc. Hai ảnh mẫu chỉ hướng dẫn trình bày, tuyệt đối không lấy số của thiết kế trong ảnh mẫu.

## 2. Link nhỏ dưới từng giá trị, bấm mở nguyên file ngay trên trang

- Ngay **bên dưới mỗi giá trị kết quả trong cùng ô**, đặt một link chữ nhỏ khoảng 11–12 px, cách số 2–3 px, ví dụ `max.rpt`, `min.rpt`, `stat.rpt`, `View log`. Mỗi số có link riêng dù cùng file. Không gom link ở cuối bảng. Không dùng nút lớn. Số ở hàng trên, link ở hàng dưới.
- Nhấn link mở một hộp thoại phủ trên trang hiện tại. Chỉ cần tên file, nút × và toàn văn file gốc trong `<pre>` chữ monospace, cuộn được cả hai chiều. Đóng bằng × hoặc Esc, trả về đúng vị trí đọc. Không chuyển trang, không mở tab khác, không tự tải file.
- Dùng một `<dialog>` chung cho mọi bảng, tách khỏi viewer ảnh. Link có href tương đối tới file thật. JS chặn điều hướng, dùng fetch khi nhấn, kiểm tra response.ok và gán textContent. Khi lỗi, hiện thông báo ngắn, không hiển thị nội dung file trước. Không cần trang viewer riêng hay tính năng tìm kiếm.
- Tự tìm nguồn thật trong thư mục web hiện có và trong `build/dv/`, `build/formal/`, `build/fe/06-yosys-synthesis/`, `build/fe/12-openroad-staprepnr/`, `build/power/`, `release/*/evidence/`, `pd/build/` của CPU. Đọc cả file bị Git ignore. Chỉ sao chép các LOG/RPT cần dẫn và phù hợp để công khai vào thư mục con của web, giữ nguyên nội dung, tách theo phiên bản và stage để tránh trùng tên. Không dùng đường dẫn tuyệt đối trên máy hay symlink tới CPU.
- Khớp đúng phiên bản, run, corner, đơn vị và loại kiểm tra. Không ghép số của v0.2.7 với fe-candidate-0.1.1. Nếu chỉ có ảnh cũ, giữ số đọc chắc chắn, ghi nhỏ “Source unavailable” khi thiếu file. Không tạo link giả hoặc tự viết lại log. Nêu file còn thiếu trong lời bàn giao, không thêm danh sách trên web.

## 3. Thêm vài ảnh kỹ thuật nếu có

Giữ wave, sơ đồ khối, FSM và layout hiện tại. Chỉ bổ sung tối đa 2–3 ảnh của tác giả vào đúng mục sẵn có nếu chưa có ảnh tương tự. Ưu tiên placement phân màu RF/ALU_WB/CTL, tổng thể detailed routing và IR drop có legend. Dùng đúng gallery, caption và cách zoom cũ. Nếu chưa có ảnh phù hợp thì bỏ qua và nhắc tên ảnh cần thêm sau. Không tạo khung chờ, không thêm ảnh terminal.

## Kiểm tra và dừng

Mở qua HTTP local. Thử link ở bảng timing và một bảng khác, kiểm tra đúng file, đóng popup không mất vị trí, ảnh còn lại zoom bình thường. So sánh trước/sau để chắc các phần ngoài phạm vi giữ nguyên. Không chạy lại EDA, không thay đổi repo CPU, không commit/push. Trả ngắn gọn đường dẫn xem local, số bảng đã sửa, ảnh đã thêm và nguồn nào còn thiếu.
