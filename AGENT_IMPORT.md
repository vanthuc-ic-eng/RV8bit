# RV8bit Clean Flow — hướng dẫn nhập nhánh Git

Gói này dựa trên chính xác cây nguồn GitHub của vanthuc-ic-eng/RV8bit tại commit 8197a4c56b5401edb1c15747ab3f184588e55d16. RTL là IF/X v0.1.1. Mọi file rtl/, ISA, SDC, OpenLane config, thứ tự synth và chỉ tiêu targets.json giữ nguyên byte. Các thay đổi chỉ tổ chức build, DV harness dùng riêng lõi này, cách chạy power, kiểm tra Docker/PDK, CI, và tài liệu. Đây là bản nguồn sạch, không có dữ liệu build, netlist đã sinh, log đo từ lần khác, baseline report, ZIP lồng, PDK hoặc thư mục .git.

## Dùng chính repo đang phát triển

Giải nén ZIP ra thư mục ngoài repository đang làm. Giữ nguyên nhánh, commit history, tag và các file riêng của chủ dự án. Từ root repo hiện tại:

    git status --short --branch
    python3 /path/to/extracted/import_clean.py --check .
    python3 /path/to/extracted/import_clean.py --apply .
    git diff --check
    git status --short
    make clean
    make check
    make doctor
    make ppa JOBS=4

Dùng đường dẫn thật cho import_clean.py. Không stage/commit/push/chuyển nhánh tự động. Script kiểm tra blob của từng tệp nguồn cũ hoặc bản mới trước khi thay; chỉ xóa các đường dẫn lịch sử đã biết với nội dung khớp. Nếu có xung đột từ sửa đổi cục bộ, không ép ghi đè. Báo file cụ thể, đọc bản mới trong RV8bit/ rồi merge thay đổi luồng chạy có chủ đích. tools/compat/docker cục bộ, nếu có, được giữ nguyên. tools/ol.py mới tự nhận cả config ID và manifest ID đã pin, kiểm tra linux/amd64 và RepoDigests. Không nới digest để bỏ qua lỗi.

129 file reports/ cũ và doc/results.md bị loại khỏi cây làm việc. Số liệu vẫn tồn tại ở commit Git cũ. Không nhập các file đó trở lại. Bản mới bỏ scripts/dashboard.py, scripts/pack_ip.py, RUN_TAG, make report, make ab, make compare và HTML. make audit chỉ kiểm tra lock hiện hành giống make check, không còn manifest lịch sử.

make clean xóa cả build/ và openlane/runs/ cũ. Nếu có build/pdk/<revision> hợp lệ, lần clean đầu tự di chuyển PDK vào cache ngoài repo. Nếu đã có cache đúng bản, giữ cache. Nếu đã export một PDK riêng bên ngoài, giữ nguyên. Nếu doctor vẫn thiếu tool, làm theo README và make setup-fe. Không tự tải lại PDK chỉ vì clean.

Chỉ dùng đường nhập này trên checkout có đúng RTL v0.1.1. Nếu nhận thấy baseline/v0.1.0 cũ, dừng tại kiểm tra; giữ nguyên RTL và DV riêng của kiến trúc cũ. Branch phát triển mới từ nguồn clean sẽ tự thừa hưởng flow. Git không tự dọn file ignore lúc switch, do đó dùng make clean trước khi switch hoặc git worktree với checkout độc lập.

## Chạy từ nguồn sạch riêng biệt

Nếu chỉ muốn thử độc lập ngoài repo hiện tại, vào thư mục RV8bit/ có Makefile và đọc README. Không bắt buộc dùng tag hoặc tải nguồn kiến trúc khác. Nếu làm với Git, giữ mỗi worktree một clone/check-out và build riêng, không symlink build giữa worktree.

## Kiểm tra lại sau nhập

- make ppa chỉ tạo một build của checkout hiện tại, không tạo ID hoặc lựa chọn latest. Xem build/run.log đầu tiên.
- DV, formal, synthesis (đúng 12 bước), STA, gate replay và power log của lần chạy có thể đọc trực tiếp ở vị trí trong README. Số liệu power chỉ của netlist vừa synth.
- Nếu chạy lại make ppa, dữ liệu cũ bị dọn trước; nếu cần giữ thì lưu riêng bên ngoài project bằng lựa chọn của chủ dự án. make clean dọn sạch generated output.
- Không có HTML hoặc baseline runner. Cấu hình đo 10 ns, AREA 0, SKY130 HD, 3 PVT, I/O, SDC, tool image và PDK không đổi. Hash lock được cập nhật cho phần script tổ chức, không nới tiêu chí.
- Khi FE chạy xong, dù timing fail, nếu netlist hợp lệ vẫn đo power rồi trả exit khác 0. Xem raw log khi có lỗi. PASS chỉ trong phạm vi FE12 và DV hiện có, chưa phải physical sign-off hoặc ngân sách PPA được duyệt.
