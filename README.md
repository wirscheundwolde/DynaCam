# DynaCam

A bicycle dashcam that runs on a hub dynamo, shaped like a bike light. An ESP32-S3 records from an OV2640 camera to microSD, and a
protected 18650 cell rides through stops. The dynamo connects straight to the board; there's no separate
USB converter. It ships with a 3D-printable weatherproof case.

![case](renders/closed.png)
![exploded](renders/exploded.png)
![board](renders/board.png)

**Status: v0.3 "tube", untested design.** The board has not been built yet.

## Form factor and mounting (v0.3)

The camera is shaped like a bike light: a 107 × 33 × 31 mm tube that hangs **below the front rack / fender
light tab or the fork crown**, not on the handlebar. Everything the rider touches is grouped:

- **Front cap:** lens window (14 × 1 mm clear disc), the camera module, and the WiFi antenna (an adhesive FPC
  antenna on the cap's inner face, fed by U.FL from the ESP32-S3-WROOM-1U). The cap is held by 4 × M2.5 screws
  with a TPU gasket. The board slides in from the front.
- **Rear wall:** USB-C and microSD side by side under one TPU plug, plus a 4-pin GX12-size panel socket for
  dynamo + light (the nut sits in a hex trap, so you tighten it from outside).
- **Left side:** RST and SAVE buttons (TPU plungers onto right-angle switches at the board edge) and the REC LED window.
- **Top:** a GoPro-style 2-prong, about ±30° pitch, M5 bolt.

Mount adapters in `case/dynacam_tube.scad` (3-prong side):
- `tab_bracket`: a 4 mm plate that sits on the existing M5/M6 bolt of the light/fender tab or fork crown,
  sandwiched between the tab and the light. The slot gives reach adjustment and a side lip stops it rotating.
- `blade_clamp`: a V-saddle for fork blades (22–36 mm) with two hose clamps (low-rider eyelets: use `tab_bracket`
  with the M5 bolt).
- `damper`: a 1.5 mm TPU washer between the prongs against vibration.

The camera usually hangs upside down, so firmware flips the image.

## Hardware

| | |
|---|---|
| Board | 88 × 28 mm, 2 layers, all SMD parts on top (JLCPCB Economic PCBA), black mask |
| Input | 6 V / 3 W hub dynamo (AC), or USB-C 5 V |
| Power path | B5819W bridge → shunt regulator (LM393 + CJ431 + AO3400A, holds 4.75–5.8 V) + SMF6.5CA clamp → TP4056 500 mA charger → protected 18650 |
| Charge window | 0–46 °C in hardware (NTC on the TP4056 TEMP pin); firmware can also pause charging via Q2 |
| Rails | TLV75801 LDOs: 3V3 always on; 2V8 / 1V2 camera rails switched by CAM_EN; switched SD supply |
| MCU | ESP32-S3-WROOM-1U-N16R8 (U.FL, external antenna), native USB for programming |
| Camera | 24-pin OV2640 FPC module (8-bit, XIAO-style pin map), FPC connector at the front edge |
| Wake | Dynamo or USB voltage wakes the ESP32 from deep sleep (VIN_SENSE on GPIO1); there is no power switch |
| Wiring | One 4-wire harness from J1 (1 DYN, 2 DYN-RET, 3 LIGHT, 4 LIGHT-RET) to the panel socket; cell leads to BT1 |
| Headlight | Optional, wired **in series** (see below); GPIO6 = light priority |

### Power budget (estimated)

- Above ~15 km/h the cell gets ~0.45 A (~1.7 W). Recording draws ~0.8–1.1 W, so the cell charges while recording.
- Around 10 km/h it roughly breaks even.
- A full 3000 mAh cell gives ~10–14 h of recording on its own.
- These figures assume no headlight. With a series headlight (below), the board only gets the surplus at low speed.

## Running a dynamo headlight at the same time

**Wire the light in series, not in parallel.** In parallel, the shunt regulator would short the light every time
it clamps the input.

Series wiring: dynamo → panel pin 1 (J1.1) → board → J1.3 (LIGHT) → headlight → J1.4 → board return → J1.2 → dynamo.
The return is passed through on the board, so it's a plain 4-wire hookup at the panel socket. **Cut JP2** when you connect a light.
With JP2 bridged (the default), the board works without a light.

A hub dynamo behaves like a ~0.5 A current source, so the light and the board carry the same current.
- **Charging:** the board drops ~5 V. Above ~20 km/h the dynamo has enough voltage for both, so the light is
  at full brightness.
- **Shunting** (cell full or charging limited): the board is a ~1 V bypass and the light gets everything.
- **Slow riding:** below ~15 km/h the extra ~5 V dims the light. Setting **GPIO6 (LIGHT_PRIO) high** forces the
  shunt on, so the board bypasses and the light gets priority. Firmware should do this at low speed, or whenever
  the cell is charged enough.
- **Safety:** D12 means GPIO6 can only pull up. Driving GPIO6 low can't move the 5.8 V clamp.
- **Lights with an off-switch:** if the switch opens the circuit, the board loses power too. Leave the light's
  switch on and use light priority instead.

## Cost (5 boards, JLCPCB)

| Item | Cost |
|---|---|
| Parts | see `tube/fab/cost.txt` (~$8.40/board, the WROOM-1U module is $5.15 of that) |
| Extended-part fees (7 × $3) | ~$21 |
| Setup + stencil | ~$9.50 |
| PCB + joint fees | ~$5 |
| **Total before shipping** | **~$78, about $16/board** |

Not included, buy separately:
- protected 18650 cell (with solder tabs or wire leads)
- OV2640 module (24-pin FPC)
- 2.4 GHz FPC antenna with U.FL pigtail, ≤ 26 × 6 mm
- 4-pin GX12 (or SP13) panel socket + cable plug, a short 4-wire harness
- M2.5 × 8 screws (4), M5 bolt + nut for the prong, 14 mm × 1 mm acrylic disc

## Files

- `tube/`: KiCad 9 project for the v0.3 board; `tube/fab/` holds the JLCPCB upload files (`gerbers.zip`,
  `bom_jlc.csv`, `cpl_jlc.csv`).
- `case/dynacam_tube.scad`: parametric tube case and mounts (`body`, `front_cap`, `gasket`, `port_plug`, `button`,
  `damper`, `tab_bracket`, `blade_clamp`). PETG/ASA for body, cap and brackets; TPU for plug, buttons, gasket, damper.
- `board/`, `case/dynacam_case.scad`: the previous 72 × 44 mm v0.2 board and box case, kept for reference.
- `renders/`: Blender renders of the board and case (`render.sh` rebuilds them), plus the schematic PDF.
- `lib/`: LCSC symbols and footprints (fetched with easyeda2kicad).

## Regenerating

`design.py` is the single source for parts, nets, LCSC numbers and placement. Run everything from inside
`tube/`:

```sh
export DYNACAM_VARIANT=tube PYTHONPATH=..
python3 ../sch_gen.py                       # schematic
python3 ../pcb_gen.py                       # placement + zones
python3 ../route_prep.py && python3 ../dsn_classes.py      # Specctra DSN: net classes, GND as tracks, 45° + layer directions
java -jar freerouting.jar -de dynacam.dsn -do dynacam.ses -mp 80   # Freerouting 2.x, Java 21+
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
- **Antenna:** the FPC antenna sits behind the front cap, about 10 mm in front of the cell. Check WiFi range before closing the case.
- **Fit:** print the body and a cap first and test-fit the board, cell and panel socket.
- **Camera FPC:** check the contact side and orientation against your OV2640 module.
- **Missing protection:** there's no USB ESD protection, and no cell protection on the board. Use a protected cell.
