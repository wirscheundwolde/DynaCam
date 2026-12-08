# DynaCam

A bicycle dashcam that runs on a hub dynamo. An ESP32-S3 records from an OV2640 camera to microSD, and a
protected 18650 cell rides through stops. The dynamo connects straight to the board; there's no separate
USB converter. It ships with a 3D-printable weatherproof case.

![board](renders/board_3d.png)
![case](renders/case_closed.png)

**Status: v0.2c, untested design.** The board has not been built yet.

## Hardware

| | |
|---|---|
| Board | 72 × 44 mm, 2 layers, all SMD parts on top (JLCPCB Economic PCBA) |
| Input | 6 V / 3 W hub dynamo (AC), or USB-C 5 V |
| Power path | SS34 bridge → shunt regulator (LM393 + CJ431 + AO3400A, holds 4.75–5.8 V) → TP4056 500 mA charger → protected 18650 |
| Charge window | 0–46 °C in hardware (NTC on the TP4056 TEMP pin); firmware can also pause charging via Q2 |
| Rails | TLV75801 LDOs: 3V3 always on; 2V8 / 1V2 camera rails switched by CAM_EN; switched SD supply |
| MCU | ESP32-S3-WROOM-1-N16R8, native USB for programming |
| Camera | 24-pin OV2640 FPC module (8-bit, XIAO-style pin map) |
| Wake | Dynamo or USB voltage wakes the ESP32 from deep sleep (VIN_SENSE on GPIO1); there is no power switch |

### Power budget (estimated)

- Above ~15 km/h the cell gets ~0.45 A (~1.7 W). Recording draws ~0.8–1.1 W, so the cell charges while recording.
- Around 10 km/h it roughly breaks even.
- A full 3000 mAh cell gives ~10–14 h of recording on its own.
- The dynamo can't power a headlight at the same time.

## Cost (5 boards, JLCPCB)

| Item | Cost |
|---|---|
| Parts | $43.46 ($8.69/board), see `board/fab/cost.txt` |
| Extended-part fees (6 × $3) | ~$18 |
| Setup + stencil | ~$9.50 |
| PCB + joint fees | ~$5 |
| **Total before shipping** | **~$76, about $15/board** |

Not included, buy separately:
- protected 18650 cell
- OV2640 module
- KF301 2-pin terminal (J1, hand-soldered)

## Files

- `board/`: KiCad 9 project for the board.
- `board/fab/`: JLCPCB upload files:
  - `gerbers.zip`
  - `bom_jlc.csv`
  - `cpl_jlc.csv`
- `case/dynacam_case.scad`: parametric OpenSCAD case, with STLs for base, lid, plunger, SD plug and gasket.
  Print base and lid in PETG or ASA; print the plunger, plug and gasket in TPU.
- `renders/`: board and case renders, plus the schematic PDF.
- `lib/`: LCSC symbols and footprints (fetched with easyeda2kicad).

## Regenerating

`design.py` is the single source for parts, nets, LCSC numbers and placement. Run everything from inside
`board/`:

```sh
export DYNACAM_VARIANT=compact DYNACAM_BOARD=72x44 DYNACAM_LAYERS=2 PYTHONPATH=..
python3 ../sch_gen.py                       # schematic
python3 ../pcb_gen.py                       # placement + zones
python3 ../route_prep.py && python3 ../dsn_classes.py      # Specctra DSN with net classes, GND routed as tracks
java -jar freerouting.jar -de dynacam.dsn -do dynacam.ses -mp 60   # Freerouting 2.x, Java 21+
python3 ../route_import.py                  # import routes, refill zones
kicad-cli pcb drc dynacam.kicad_pcb
sh ../fab.sh                                # gerbers, BOM, CPL, cost
```

## Known items to review before ordering

- **DRC:**
  - 0 unconnected items.
  - 4 clearance hits come from the USB-C footprint's own pad pitch.
  - The rest are silkscreen overlaps.
- **Battery polarity:** check it against the BT1 silkscreen (pad 1 = +, pad 2 = −).
- **Camera FPC:** check the contact side and orientation against your OV2640 module.
- **Missing protection:** there's no USB ESD protection, and no cell protection on the board. Use a protected cell.
