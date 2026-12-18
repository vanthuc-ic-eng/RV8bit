# Nạp gói Front-end trong OpenROAD GUI (chỉ xem thiết kế)

Gói `FE_RELEASE_CANDIDATE` hiện chưa được nghiệm thu. Đọc `manifest.json`,
`HANDOFF.md`, `evidence/acceptance.rpt`, rồi kiểm tra checksum trước khi nạp.
Các đường `technology_views.*.host_path` trong manifest trỏ tới PDK revision
đã khóa trên máy này. Khi chuyển máy, cài đúng revision và đối chiếu SHA-256.

```bash
export FE_RELEASE="$(realpath release/fe-candidate-0.1.1)"
(cd "$FE_RELEASE" && sha256sum --check SHA256SUMS)
export PDK_ROOT="/home/nguyen-van-thuc/.volare/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af"
```

Tạo một Tcl **ngoài gói** với các lệnh chỉ đọc sau. Đường `/release` và
`/sky-pdk` dùng cho container. Không gọi `initialize_floorplan`, placement,
PDN hay routing trong bước xem FE này.

```tcl
set pdk /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd
read_lef $pdk/techlef/sky130_fd_sc_hd__nom.tlef
read_lef $pdk/lef/sky130_fd_sc_hd.lef
read_liberty $pdk/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_verilog /release/netlist/riscv_mini.nl.v
link_design riscv_mini
read_sdc /release/constraints/riscv_mini.sdc
puts "FE netlist and constraints loaded; no physical implementation has run."
```

Với X11 và Docker image đã khóa, lưu Tcl ở một đường dẫn trên host rồi mount
nó chỉ đọc dưới `/input/load.tcl`:

```bash
docker run --rm --pull=never --platform=linux/amd64 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e DISPLAY \
  -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
  -v "$FE_RELEASE":/release:ro -v "$PDK_ROOT":/sky-pdk:ro \
  -v /absolute/path/to/load.tcl:/input/load.tcl:ro \
  --entrypoint openroad \
  ghcr.io/efabless/openlane2@sha256:1c85892f7e745780c4c6bf634205f53761e34e1eab124b057889975cc5908000 \
  -gui /input/load.tcl
```

GUI cần X11/Xauthority được host cho phép; lệnh trên chưa được chạy trong
phiên FE này. Nạp netlist không tạo die, rows hay vị trí cell. Việc nghiên cứu
và quyết định floorplan thuộc giai đoạn PD riêng.
