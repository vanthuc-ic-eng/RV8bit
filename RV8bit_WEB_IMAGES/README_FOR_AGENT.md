# RV8bit — bộ ảnh cập nhật website (18/12/2026)

## Yêu cầu Agent

- Chỉ dùng bộ ảnh mới để bổ sung vào **website hiện tại**: repo web `vanthuc-ic-eng.github.io`, phạm vi `public/rv8bit-report/`. Xác nhận đúng repo trên máy tác giả; CPU ở `/workspace/projects/RV8bit`.
- Giữ nguyên form, sidebar, CSS, JS, anchor, trình zoom ảnh và nội dung/bảng đã đúng. Không dựng website mới. Không thay đổi RTL, flow PD, chạy lại EDA hoặc commit/push ngoài yêu cầu.
- Đây là ảnh của tác giả từ `anh.zip`, ngày 18/12/2026. Dùng cho mục pipeline v0.1.0 / manual PD tương ứng sau khi xác nhận release/run thật từ `pd/run.sh` và manifest. Không gán ảnh này cho baseline hay v0.2.7 lịch sử.
- Đưa ảnh vào thư mục ảnh hiện có (ví dụ `images/manual-pd/<filename>`); cập nhật manifest ảnh nếu web sử dụng. Tránh trùng tên, dùng đường dẫn tương đối. Nếu web đã có ảnh cùng công đoạn, thay đúng ảnh cũ bằng ảnh mới tương ứng thay vì lặp ảnh. Không xóa ảnh lịch sử của run khác.
- Ưu tiên ảnh chính và sử dụng gallery/zoom sẵn có cho các góc nhìn phụ (placement, metal 1–5, ảnh phóng to, timing). Không tạo thêm khu vực dashboard. Dùng đúng caption ngắn, ảnh PNG giữ nguyên byte gốc.
- Luồng: DV hazard → floorplan → pins → tapcell → PDN → global placement → detailed placement và groups/density → CTS → global routing → detailed routing → RC extraction/post-route STA → power. Clock tree sau route thuộc mục timing/clock, khác ảnh CTS trước route.
- Các caption và số đọc từ ảnh là gợi ý, không thay thế LOG/RPT. Setup/hold phải kiểm tra đúng corner, group/path và điều kiện 10 ns trước khi điền số vào website; không suy tất cả corner PASS chỉ từ ảnh. Không lấy công suất hoặc voltage drop từ ảnh cũ. Số PPA giữ theo nguồn thật trên máy, kèm link RPT/LOG như yêu cầu web trước đó.
- **IR drop:** trong ZIP gốc chỉ có ảnh IR drop không tô heatmap; không đưa lên web, không lấy số từ legend trống. Nếu cần, giữ bảng VPWR/VGND theo CSV/log thật cùng run (nếu có), không tạo ảnh giả. Heatmap power mới không phải IR drop. Không dùng ảnh power cũ 22:24:18.
- Kiểm tra sau khi chèn: mở trang qua HTTP local, không link ảnh lỗi, ảnh zoom rõ, không ảnh trùng/nhầm phiên bản, không thay giao diện. Báo tác giả ảnh thêm/thay và ghi rõ chưa có IR drop trực quan hợp lệ. Không thêm ảnh terminal/error/script lên website.

## Danh mục ảnh (đường dẫn trong ZIP)

| Ảnh đã đặt tên | Tên ảnh nguồn trong anh.zip | Caption gợi ý |
|---|---|---|
| `images/frontend/v0.1.0/01-pipeline-hazard.png` | Screenshot from 2026-12-18 21-46-22.png | GTKWave — waveform kiểm tra pipeline hazard. |
| `images/manual-pd/01-floorplan-rows.png` | Screenshot from 2026-12-18 21-55-15.png | Floorplan — die/core và các hàng standard cell. |
| `images/manual-pd/02-pin-placement.png` | Screenshot from 2026-12-18 21-56-05.png | Pin placement — các chân I/O trên biên. |
| `images/manual-pd/03-tapcell-endcap.png` | Screenshot from 2026-12-18 21-57-57.png | Tapcell/endcap — các cột cell vật lý và cell biên. |
| `images/manual-pd/04-pdn.png` | Screenshot from 2026-12-18 21-58-56.png | PDN — rail met1, strap met4/met5; I/O vẫn hiện. |
| `images/manual-pd/05-global-placement-pdn.png` | Screenshot from 2026-12-18 22-00-28.png | Global placement — standard cell cùng lưới nguồn. |
| `images/manual-pd/06-global-placement-cells.png` | Screenshot from 2026-12-18 22-02-33.png | Global placement — phân bố cell, ẩn các lớp metal để dễ quan sát. |
| `images/manual-pd/07-detailed-placement.png` | Screenshot from 2026-12-18 22-03-57.png | Detailed placement — cell xếp theo hàng và vùng. |
| `images/manual-pd/08-placement-groups.png` | Screenshot from 2026-12-18 22-04-39.png | Placement groups — các vùng màu theo module; đối chiếu groups.tcl trước khi ghi tên từng màu. |
| `images/manual-pd/09-placement-density.png` | Screenshot from 2026-12-18 22-09-56.png | Placement density heatmap — phân bố mật độ cell, có thang màu. |
| `images/manual-pd/10-cts-clock-tree.png` | Screenshot from 2026-12-18 22-11-18.png | Sau CTS — clock tree viewer và các nhánh clock trước detailed routing. |
| `images/manual-pd/11-routing-congestion.png` | Screenshot from 2026-12-18 22-13-19.png | Global routing — heatmap mức sử dụng tài nguyên định tuyến. |
| `images/manual-pd/12-detailed-routing.png` | Screenshot from 2026-12-18 22-14-38.png | Detailed routing — tổng thể layout với các lớp metal hiển thị. |
| `images/manual-pd/13-routing-met1.png` | Screenshot from 2026-12-18 22-14-59.png | Detailed routing — lớp met1. |
| `images/manual-pd/14-routing-met2.png` | Screenshot from 2026-12-18 22-15-04.png | Detailed routing — lớp met2. |
| `images/manual-pd/15-routing-met3.png` | Screenshot from 2026-12-18 22-15-08.png | Detailed routing — lớp met3. |
| `images/manual-pd/16-routing-met4.png` | Screenshot from 2026-12-18 22-15-12.png | Detailed routing — lớp met4. |
| `images/manual-pd/17-routing-met5.png` | Screenshot from 2026-12-18 22-15-19.png | Detailed routing — lớp met5. |
| `images/manual-pd/18-routing-closeup.png` | Screenshot from 2026-12-18 22-16-04.png | Detailed routing — phóng đại dây, via và hình học cell. |
| `images/manual-pd/19-post-route-setup.png` | Screenshot from 2026-12-18 22-49-16.png | Post-route STA — đường setup được chọn, slack +0.446 ns trên GUI. |
| `images/manual-pd/20-post-route-hold.png` | Screenshot from 2026-12-18 22-52-24.png | Post-route STA — đường hold được chọn, slack +0.091 ns trên GUI. |
| `images/manual-pd/21-post-route-clock-ff.png` | Screenshot from 2026-12-18 22-54-57.png | Post-route clock tree — corner FF, các nhánh định tuyến thực. |
| `images/manual-pd/22-post-route-power-density.png` | Screenshot from 2026-12-18 22-57-36.png | Power density — heatmap mới nhất; không có legend nên chỉ minh họa phân bố định tính. |

## Ảnh không đưa vào gói

20/43 ảnh nguồn được loại vì trùng góc nhìn, bản cũ, cửa sổ thao tác, log/script hoặc lỗi GUI. Các ảnh setup/hold không phải worst path đã thấy trong trao đổi không được dùng thay cho hai ảnh STA đã chọn. Bản power density lúc 22:24:18 là ảnh cũ. Bản IR drop 22:29:15 không hiện heatmap. Không có ảnh GDS/DRC/LVS signoff trong bộ này; không kết luận tapeout-ready từ các screenshot.
