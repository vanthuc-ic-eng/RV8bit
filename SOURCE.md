# Provenance

Based on [RV8bit, upstream revision 56cba81](https://github.com/united-research-collective/rv_8bit/tree/56cba810435cc736f3eea70dda896adf33bef7d1). The CPU in this package implements a ready/valid completion protocol for instruction and data memory.

The working edition adds a single-phase ready/valid interface. Modified modules are riscv_mini, controller and datapath. SDC extends existing I/O lists only. Project code includes a new verification harness, bounded SAT checks, experiment scripts and native tool output. No outside memory macro, SoC, accelerators or pipeline are included. Source rights remain with their respective owners. No new redistribution license has been assigned.

Tool versions and third-party rights are independent of this source package. PDK files, executable tools, Liberty files and Docker layers are not redistributed. The generated mapped Verilog references SKY130 cell names. Obtain cell models separately for gate simulation. External sources for reproduction include [OpenLane 2](https://github.com/efabless/openlane2) and [Volare release](https://github.com/chipfoundry/volare/releases/tag/sky130-0fe599b2afb6708d281543108caf8310912f54af).
