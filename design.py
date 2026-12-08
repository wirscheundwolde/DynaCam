"""DynaCam v0.2 - single source of truth: parts, nets, LCSC numbers, placement hints.

v0.2 = cost-optimised for JLCPCB Economic PCBA: basic / preferred parts wherever possible.
Extended (loading-fee) parts left: ESP32-S3 module, USB-C, camera FPC, microSD, TLV75801 (x3, one fee),
NTC thermistor (cold/hot charge cut-off).
THT parts (dynamo terminal, 18650 holder) are hand-soldered and excluded from the JLC BOM (hand=True).
Optional low-speed compensation caps are DNP (dnp=True).

Each part: ref, sym, fp, val, lcsc, pins {pin: net}, at/near, rot, side, block.
"""
import os

P = []


def part(ref, sym, fp, val, lcsc, pins, at=None, near=None, rot=0, side="F", block="", dnp=False, hand=False):
    P.append(dict(ref=ref, sym=sym, fp=fp, val=val, lcsc=lcsc, pins=pins, at=at, near=near, rot=rot, side=side,
                  block=block, dnp=dnp, hand=hand))


FP = dict(R0603="Resistor_SMD:R_0603_1608Metric", C0603="Capacitor_SMD:C_0603_1608Metric",
          C0805="Capacitor_SMD:C_0805_2012Metric", LED0805="LED_SMD:LED_0805_2012Metric")
LC_R = {"1k": "C21190", "5.6k": "C23189", "120k": "C25808", "2.4k": "C22940", "4.7k": "C23162", "5.1k": "C23186", "10k": "C25804", "20k": "C4184",
        "22k": "C31850", "24k": "C23352", "82k": "C23254", "100k": "C25803", "220k": "C22961", "1M": "C22935"}
LC_C = {"100nF": ("C0603", "C14663"), "1uF": ("C0603", "C15849"), "10uF": ("C0805", "C15850"),
        "22uF": ("C0805", "C45783")}
SOT23 = "dyn:SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR"


def R(ref, val, a, b, near, block):
    part(ref, "Device:R", FP["R0603"], val, LC_R[val], {"1": a, "2": b}, near=near, block=block)


def C(ref, val, a, b, near, block):
    fp, lc = LC_C[val]
    part(ref, "Device:C", FP[fp], val, lc, {"1": a, "2": b}, near=near, block=block)


def SS34(ref, k, a, near=None, at=None, rot=0, block=""):
    part(ref, "dyn:SS34_C8678", "dyn:SMA_L4.3-W2.6-LS5.2-RD", "SS34", "C8678", {"1": k, "2": a}, at=at, near=near,
         rot=rot, block=block)


def LDO(ref, vin, en, vout, fb, rtop, rbot, near, block, rnames):
    """TLV75801 adjustable LDO, Vout = 0.55 V * (1 + Rtop/Rbot)."""
    part(ref, "dyn:TLV75801PDBVR", "dyn:SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BR", "TLV75801 %s" % vout, "C2877852",
         {"1": vin, "2": "GND", "3": en, "4": fb, "5": vout}, near=near, block=block)
    R(rnames[0], rtop, vout, fb, near, block)
    R(rnames[1], rbot, fb, "GND", near, block)
    C(rnames[2], "1uF", vin, "GND", near, block)
    C(rnames[3], "10uF" if vout == "3V3" else "1uF", vout, "GND", near, block)


# ---------------------------------------------------------------- 1. Dynamo input + rectifier
B = "1 Dynamo input"
part("J1", "dyn:KF301-5.0-2P", "dyn:CONN-TH_P5.00_KF301-5.0-2P", "Dynamo (hand-solder)", "C474881",
     {"1": "DYN_A", "2": "DYN_RET"}, at=(5.5, 8), rot=90, block=B, hand=True)
# Optional dynamo headlight IN SERIES (a parallel light would be shorted by the shunt regulator):
# dynamo -> J1.1 -> bridge -> J5.1 -> light -> J5.2 -> DYN_RET -> J1.2 -> dynamo.
# JP2 (bridged copper) closes the loop when no light is fitted; cut JP2 when connecting a light.
part("J5", "dyn:KF301-5.0-2P", "dyn:CONN-TH_P5.00_KF301-5.0-2P", "Light, series (hand-solder)", "C474881",
     {"1": "DYN_B", "2": "DYN_RET"}, at=(5.5, 20), rot=90, block=B, hand=True)
part("JP2", "Jumper:SolderJumper_2_Bridged", "Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm",
     "No light: keep bridged / cut for light", "", {"1": "DYN_B", "2": "DYN_RET"}, near=(6, 26), block=B)
# optional series compensation (2x470uF back-to-back): DNP, JP1 bridged by default. Cut JP1 if you fit C1/C2.
part("C1", "dyn:ERS1VM471G16OT", "dyn:CAP-TH_BD10.0-P5.00-D1.0-FD", "470uF 35V (DNP, optional)", "C106703",
     {"1": "DYN_A", "2": "CMID"}, at=(16, 6.5), block=B, dnp=True)
part("C2", "dyn:ERS1VM471G16OT", "dyn:CAP-TH_BD10.0-P5.00-D1.0-FD", "470uF 35V (DNP, optional)", "C106703",
     {"1": "AC1", "2": "CMID"}, at=(16, 17.5), block=B, dnp=True)
part("JP1", "Jumper:SolderJumper_2_Bridged", "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
     "Comp. bypass (cut to use C1/C2)", "", {"1": "DYN_A", "2": "AC1"}, near=(6, 16), block=B)
for ref, a, k, xy in [("D1", "AC1", "VRECT", (25, 5)), ("D2", "DYN_B", "VRECT", (30, 5)),
                      ("D3", "GND", "AC1", (25, 13)), ("D4", "GND", "DYN_B", (30, 13))]:
    SS34(ref, k, a, at=xy, rot=90, block=B)

# ---------------------------------------------------------------- 2. Shunt regulator: VIN held at 4.75..5.8 V
B = "2 Shunt regulator"
part("Q1", "dyn:AO3400A", SOT23, "AO3400A", "C20917", {"1": "SHUNT_G", "2": "GND", "3": "VRECT"},
     at=(35, 6), block=B)   # shorts the dynamo (current-limited ~0.5 A, ~10 mW in the FET)
SS34("D5", "VIN", "VRECT", at=(35, 13), rot=90, block=B)
for i, xy in enumerate([(38, 18), (38, 21), (38, 24)]):
    C("C%d" % (3 + i), "22uF", "VIN", "GND", xy, B)
part("D6", "dyn:SMBJ6.5CA_C7420377", "dyn:SMB_L4.6-W3.5-LS5.3-BI", "SMBJ6.5CA", "C7420377",
     {"1": "VIN", "2": "GND"}, near=(17, 44), block=B)   # backup clamp, protects TP4056 (8 V abs max)
R("R3", "1k", "VIN", "VREF", (21, 31), B)
part("U1", "dyn:CJ431_C3113", "dyn:SOT-23-3_L2.9-W1.6-P1.90-LS2.8-BR", "CJ431 2.5V", "C3113",
     {"1": "VREF", "2": "VREF", "3": "GND"}, near=(21, 35), block=B)
part("U2", "dyn:LM393DR2G", "dyn:SOIC-8_L5.0-W4.0-P1.27-LS6.0-BL", "LM393", "C7955",
     {"1": "SHUNT_G", "2": "VREF", "3": "SENSE", "4": "GND", "5": "GND", "6": "VREF", "8": "VIN"},
     near=(26, 35), block=B)
C("C6", "100nF", "VIN", "GND", (26, 39), B)
R("R4", "22k", "VIN", "SENSE", (30, 31), B)      # on at 5.8 V, off at 4.75 V
R("R5", "20k", "SENSE", "GND", (30, 35), B)
R("R6", "100k", "SHUNT_G", "SENSE", (30, 39), B)
R("R7", "10k", "VIN", "SHUNT_G", (26, 31), B)
# Light priority: ESP32 GPIO6 high pulls SENSE above VREF -> shunt stays on -> board becomes a ~1 V bypass and a
# series headlight gets the full dynamo current (use at low speed / when the cell is full).
# D12 means the GPIO can only ever pull SENSE up: a GPIO driven low can't shift the shunt threshold (over-voltage).
part("D12", "Device:D", "Diode_SMD:D_SOD-323", "1N5819WS", "C191023", {"1": "PRIO_D", "2": "LIGHT_PRIO"},
     near=(30, 33), block=B)
LC_R["4.7k"] = "C23162"
R("R50", "4.7k", "PRIO_D", "SENSE", (30, 35), B)

# ---------------------------------------------------------------- 3. Charger TP4056 (linear, 500 mA)
B = "3 Charger"
part("U3", "dyn:TP4056", "dyn:ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP", "TP4056", "C16581",
     {"1": "NTC", "2": "PROG", "3": "GND", "4": "VIN", "5": "VBAT", "6": "DONE_N", "7": "CHRG_N", "8": "CHG_EN",
      "9": "GND"}, at=(47, 10), block=B)
# Hardware charge window ~0..46 C: TP4056 charges only while 0.45*VIN < V(TEMP) < 0.8*VIN.
# 10k B3380 NTC || 120k to GND, 5.6k to VIN  ->  ratio 0.80 at 0 C, 0.45 at ~46 C. Placed near the cell leads.
R("R15", "5.6k", "VIN", "NTC", (8, 40), "4 Battery")
R("R16", "120k", "NTC", "GND", (8, 42), "4 Battery")
part("TH1", "Device:Thermistor_NTC", FP["R0603"], "10k B3380 NTC", "C524647", {"1": "NTC", "2": "GND"},
     near=(5, 42), block="4 Battery")
R("R8", "2.4k", "PROG", "GND", (50, 15), B)      # 1200 / 2.4k = 500 mA
C("C9", "10uF", "VIN", "GND", (44, 15), B)
C("C10", "10uF", "VBAT", "GND", (47, 15), B)
R("R9", "100k", "VIN", "CHG_EN", (44, 18), B)
part("Q2", "dyn:AO3400A", SOT23, "AO3400A", "C20917", {"1": "CHG_INH", "2": "GND", "3": "CHG_EN"},
     near=(47, 21), block=B)   # ESP32 pauses charging below 0 C / above 45 C
R("R11", "100k", "CHG_INH", "GND", (50, 21), B)
R("R13", "10k", "CHRG_N", "3V3", (68, 16), B)
R("R14", "10k", "DONE_N", "3V3", (68, 19), B)

# ---------------------------------------------------------------- 4. Battery: protected 18650 (has its own PCM)
B = "4 Battery"
part("BT1", "dyn:BH-18650-A1AJ005", "dyn:BAT-TH_BH-18650-A1AJ005", "18650 holder (hand-solder, PROTECTED cell)",
     "C5290176", {"1": "GND", "2": "VBAT"}, at=(44, 25), side="B", block=B, hand=True)

# ---------------------------------------------------------------- 5. System power: USB-C, power path, LDOs
B = "5 System power"
part("J2", "dyn:TYPE-C-31-M-12", "dyn:USB-C_SMD-TYPE-C-31-M-12_1", "USB-C", "C165948",
     {"A1B12": "GND", "B1A12": "GND", "A4B9": "VBUS", "B4A9": "VBUS", "A5": "CC1", "B5": "CC2",
      "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN", "1": "GND", "2": "GND", "3": "GND",
      "4": "GND"}, at=(95.3, 36), rot=90, block=B)
R("R17", "5.1k", "CC1", "GND", (89, 38), B)
R("R18", "5.1k", "CC2", "GND", (89, 40), B)
SS34("D9", "VSYS", "VBUS", near=(84, 41), block=B)
SS34("D11", "VIN", "VBUS", near=(56, 22), block=B)    # USB also charges the cell via TP4056
part("Q4", "dyn:AO3401A", "dyn:SOT-23_L2.9-W1.3-P1.90-LS2.4-BR", "AO3401A", "C15127",
     {"1": "VBUS", "2": "VSYS", "3": "VBAT"}, near=(78, 41), block=B)
R("R19", "100k", "VBUS", "GND", (84, 37), B)
LDO("U7", "VSYS", "VSYS", "3V3", "FB33", "100k", "20k", (74, 26), B, ("R40", "R41", "C16", "C17"))   # 3.30 V
LDO("U8", "VSYS", "CAM_EN", "2V8", "FB28", "82k", "20k", (78, 46), B, ("R42", "R43", "C19", "C20"))  # 2.81 V
LDO("U9", "VSYS", "CAM_EN", "1V2", "FB12", "24k", "20k", (74, 47), B, ("R44", "R45", "C21", "C31"))  # 1.21 V
R("R46", "100k", "CAM_EN", "GND", (78, 49), B)
# switched SD-card supply (lets the ESP32 deep-sleep at ~40 uA total; no power switch needed)
part("Q5", "dyn:AO3401A", "dyn:SOT-23_L2.9-W1.3-P1.90-LS2.4-BR", "AO3401A", "C15127",
     {"1": "SD_PWR_N", "2": "3V3", "3": "SD_VDD"}, near=(70, 34), block=B)
R("R47", "100k", "3V3", "SD_PWR_N", (70, 37), B)

# ---------------------------------------------------------------- 6. ESP32-S3 + UI
B = "6 MCU"
esp = {"1": "GND", "40": "GND", "41": "GND", "2": "3V3", "3": "EN", "4": "CHRG_N", "5": "DONE_N", "6": "LIGHT_PRIO",
       "7": "SD_CLK", "8": "CAM_Y2", "9": "CAM_Y5", "10": "CAM_Y3", "11": "CAM_Y4", "12": "SD_D0",
       "13": "USB_DN", "14": "USB_DP", "15": "LED", "16": "CAM_EN", "17": "SD_CMD", "18": "CAM_XCLK",
       "19": "CAM_Y8", "20": "CAM_Y7", "21": "CAM_PCLK", "22": "CAM_Y6", "23": "SD_D3", "24": "CAM_HREF",
       "25": "CAM_Y9", "27": "BOOT", "31": "CAM_VSYNC", "32": "CAM_SIOC", "33": "CAM_SIOD", "34": "SD_PWR_N",
       "35": "CHG_INH", "36": "RXD", "37": "TXD", "38": "VBAT_SENSE", "39": "VIN_SENSE"}
# pin16 = GPIO46 (strapping: must be low at reset -> R46 pull-down keeps camera off and boot mode normal)
part("U10", "dyn:ESP32-S3-WROOM-1", "dyn:WIRELM-SMD_ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N16R8", "C2913202",
     esp, at=(90, 17.5), block=B)
C("C22", "22uF", "3V3", "GND", (79, 9), B)
C("C23", "100nF", "3V3", "GND", (79, 12), B)
R("R21", "10k", "3V3", "EN", (79, 15), B)
C("C24", "1uF", "EN", "GND", (79, 18), B)
part("SW2", "dyn:TS-1187A-B-A-B", "dyn:SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5", "RESET", "C318884",
     {"1": "EN", "2": "EN", "3": "GND", "4": "GND"}, at=(74, 4.5), block=B)
part("SW3", "dyn:TS-1187A-B-A-B", "dyn:SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5", "BOOT / SAVE CLIP", "C318884",
     {"1": "BOOT", "2": "BOOT", "3": "GND", "4": "GND"}, at=(74, 12), block=B)
part("D10", "Device:LED", FP["LED0805"], "green", "C2297", {"1": "LED_K", "2": "LED"}, near=(73, 19), block=B)
R("R20", "1k", "LED_K", "GND", (73, 22), B)
R("R22", "1M", "VBAT", "VBAT_SENSE", (64, 27), B)
R("R23", "1M", "VBAT_SENSE", "GND", (64, 30), B)
C("C25", "100nF", "VBAT_SENSE", "GND", (64, 33), B)
R("R24", "10k", "VIN", "VIN_SENSE", (60, 27), B)   # k=2/3: USB 4.65 V -> 3.1 V = logic high -> ext0 wake (GPIO1)
R("R25", "20k", "VIN_SENSE", "GND", (60, 30), B)
C("C26", "100nF", "VIN_SENSE", "GND", (60, 33), B)
for ref, net, xy in [("TP1", "TXD", (68, 30)), ("TP2", "RXD", (68, 33)), ("TP3", "GND", (68, 36))]:
    part(ref, "Connector:TestPoint", "TestPoint:TestPoint_Pad_D1.5mm", net, "", {"1": net}, near=xy, block=B)

# ---------------------------------------------------------------- 7. Camera (OV2640 24-pin DVP FPC)
B = "7 Camera"
cam = {"2": "GND", "3": "CAM_SIOD", "4": "2V8", "5": "CAM_SIOC", "6": "CAM_RST", "7": "CAM_VSYNC",
       "8": "GND", "9": "CAM_HREF", "10": "1V2", "11": "3V3", "12": "CAM_Y9", "13": "CAM_XCLK",
       "14": "CAM_Y8", "15": "GND", "16": "CAM_Y7", "17": "CAM_PCLK", "18": "CAM_Y6", "19": "CAM_Y2",
       "20": "CAM_Y5", "21": "CAM_Y3", "22": "CAM_Y4", "25": "GND", "26": "GND"}   # PWDN tied low; power via CAM_EN
part("J3", "dyn:AFC01-S24FCA-00", "dyn:FPC-SMD_24P-P0.50_AFC01-S24FCA-00", "Camera FPC 24P", "C262669",
     cam, at=(88, 46), block=B)
R("R27", "4.7k", "3V3", "CAM_SIOD", (92, 42), B)
R("R28", "4.7k", "3V3", "CAM_SIOC", (95, 42), B)
R("R30", "10k", "2V8", "CAM_RST", (85, 42), B)
C("C27", "100nF", "CAM_RST", "GND", (85, 44), B)
C("C28", "100nF", "2V8", "GND", (82, 44), B)

# ---------------------------------------------------------------- 8. microSD (SPI or SDMMC 1-bit), switched supply
B = "8 microSD"
part("J4", "dyn:TFPUSH", "dyn:TF-SMD_TF-PUSH", "microSD", "C393941",
     {"1": "SD_D2", "2": "SD_D3", "3": "SD_CMD", "4": "SD_VDD", "5": "SD_CLK", "6": "GND", "7": "SD_D0",
      "8": "SD_D1", "10": "GND", "11": "GND", "12": "GND", "13": "GND"}, at=(63.5, 41.5), block=B)
for i, (n, xy) in enumerate([("SD_D0", (53, 41)), ("SD_D1", (53, 43)), ("SD_D2", (53, 45)), ("SD_D3", (56, 33)),
                             ("SD_CMD", (59, 36))]):
    R("R%d" % (31 + i), "10k", "SD_VDD", n, xy, B)
C("C29", "10uF", "SD_VDD", "GND", (71, 37), B)
C("C30", "100nF", "SD_VDD", "GND", (71, 40), B)

BOARD = (100.0, 50.0)

# ======================================================================= compact variant
# Battery off-board (protected 18650 with leads soldered to pads); no optional comp caps.
VARIANT = os.environ.get("DYNACAM_VARIANT", "full")
if VARIANT == "compact":
    BOARD = tuple(float(v) for v in os.environ.get("DYNACAM_BOARD", "62x42").split("x"))  # compact
    W, H = BOARD
    HOLES = []
    LAYERS = int(os.environ.get("DYNACAM_LAYERS", "4"))
    P[:] = [p for p in P if p["ref"] not in ("C1", "C2", "JP1", "TP2")]  # TP2: UART RX not needed (native USB)
    next(p for p in P if p["ref"] == "U10")["pins"].pop("36")   # RXD unused without TP2 -> no-connect
    for p in P:   # without the optional caps AC1 is simply DYN_A
        for k, v in p["pins"].items():
            if v == "AC1":
                p["pins"][k] = "DYN_A"
    # Hand placement (x, y, rot) on the 72 x 44 board, origin top-left. Blocks left->right:
    # dynamo bridge | shunt regulator | charger | buttons | ESP32 support column | module (antenna flush top-right).
    # Row y=20: three LDO cells (in-cap | LDO | out-cap, FB divider below). Row y=27.2: SD pull-ups, SD switch,
    # sense dividers. Row y=35: camera passives above the FPC. Power path + CC resistors beside the USB-C.
    L = {
        # edge connectors / module
        "U10": (62.1, 16.45, 0), "J2": (67.3, 32.5, 90), "J3": (45, 40.0, 0), "J4": (23, 35.5, 0),
        "J1": (3.2, 6.8, 90), "J5": (3.2, 17.8, 90), "JP2": (5.5, 24.6, 0), "BT1": (3.0, 33.5, 90),
        # 1 dynamo bridge: pad columns DYN | VRECT/GND
        "D1": (12.5, 2.2, 180), "D3": (12.5, 5.4, 0), "D4": (12.5, 8.6, 0), "D2": (12.5, 11.8, 180),
        # 2 shunt regulator
        "D5": (20.5, 2.2, 180), "Q1": (20.0, 7.0, 0), "D6": (20.5, 12.6, 0),
        "C3": (25.0, 5.2, 0), "C4": (25.0, 7.3, 0), "C5": (25.0, 9.4, 0),
        "U2": (13.0, 18.5, 0), "C6": (9.6, 17.0, 90), "R50": (17.4, 23.9, 90), "D12": (20.2, 23.9, 270), "R3": (18.2, 16.2, 0), "U1": (18.2, 19.8, 0),
        "R7": (10.2, 24.4, 90), "R6": (12.0, 24.4, 90), "R4": (13.8, 24.4, 90), "R5": (15.6, 24.4, 90),
        "TH1": (7.2, 28.0, 90),
        # 3 charger
        "Q2": (28.6, 2.6, 0), "R11": (28.8, 5.5, 0), "R9": (28.8, 7.3, 0), "U3": (34.0, 7.0, 0),
        "R16": (30.6, 13.0, 90), "R15": (32.4, 13.0, 90), "R8": (34.2, 13.0, 90),
        "C10": (38.8, 4.1, 0), "C9": (38.8, 9.9, 0),
        # buttons + LED (under the lid plunger / pinhole / light hole)
        "SW3": (45.0, 4.0, 0), "SW2": (45.0, 10.6, 0), "D10": (45.0, 15.0, 0), "R20": (45.0, 16.8, 0),
        # ESP32 support column, next to module pins 2..5
        "C22": (50.8, 8.4, 0), "C23": (50.8, 10.4, 0), "R21": (50.8, 12.1, 0), "C24": (50.8, 13.8, 0),
        "R13": (50.8, 15.5, 0), "R14": (50.8, 17.2, 0),
        # LDO row: 3V3 | 2V8 | 1V2
        "C17": (26.6, 20.0, 90), "U7": (30.0, 20.0, 0), "C16": (33.2, 20.0, 90),
        "R40": (29.1, 23.3, 90), "R41": (30.9, 23.3, 90),
        "C20": (35.8, 20.0, 90), "U8": (39.0, 20.0, 0), "C19": (42.2, 20.0, 90),
        "R42": (38.1, 23.3, 90), "R43": (39.9, 23.3, 90), "R46": (43.4, 23.3, 90),
        "C31": (44.8, 20.0, 90), "U9": (48.0, 20.0, 0), "C21": (51.2, 20.0, 90),
        "R44": (47.1, 23.3, 90), "R45": (48.9, 23.3, 90),
        # row above the SD socket: pull-ups, SD supply switch, sense dividers
        "R31": (17.5, 27.2, 90), "R32": (19.3, 27.2, 90), "R33": (21.1, 27.2, 90), "R34": (22.9, 27.2, 90),
        "R35": (24.7, 27.2, 90), "R47": (26.5, 27.2, 90), "C30": (28.3, 27.2, 90), "C29": (30.2, 27.2, 90),
        "Q5": (33.0, 27.2, 90),
        "R22": (36.0, 27.2, 90), "R23": (37.8, 27.2, 90), "C25": (39.6, 27.2, 90),
        "R24": (41.4, 27.2, 90), "R25": (43.2, 27.2, 90), "C26": (45.0, 27.2, 90),
        # camera passives above the FPC
        "R27": (40.0, 35.0, 90), "R28": (41.8, 35.0, 90), "R30": (43.6, 35.0, 90), "C27": (45.4, 35.0, 90),
        "C28": (47.2, 35.0, 90),
        # USB power path + CC
        "D11": (57.6, 28.8, 0), "D9": (57.6, 32.0, 0), "Q4": (57.6, 35.4, 0), "R19": (57.6, 37.9, 0),
        "R17": (60.8, 40.6, 90), "R18": (62.6, 40.6, 90), "TP1": (56.0, 41.0, 0), "TP3": (66.5, 41.0, 0),
    }
    CORNER_R = 2.0
    STACKUP_COLORS = {"mask": "Black", "silk": "White"}   # JLC: black mask, white legend, HASL (no colour fee on 2L)
    SILK = [("DynaCam", 8.0, 39.6, 1.6), ("v0.2c  dynamo dashcam", 8.0, 42.0, 0.8),
            ("3V3", 30.0, 17.0, 0.8), ("2V8", 39.0, 17.0, 0.8), ("1V2", 48.0, 17.0, 0.8),
            ("DYNAMO", 8.2, 6.8, 0.8, 90), ("LIGHT", 8.2, 17.8, 0.8, 90),
            ("CUT JP2 = LIGHT", 6.6, 26.4, 0.8), ("+", 5.6, 33.5, 1.2), ("-", 5.6, 28.9, 1.2),
            ("SAVE", 45.0, 0.9, 0.8), ("RST", 40.95, 10.6, 0.8, 90),
            # back side (mirrored): wiring notes, link, and a placeholder where JLCPCB prints its order number
            ("DynaCam v0.2c", 36.0, 6.0, 1.5, 0, "B"),
            ("dynamo-powered bicycle dashcam", 36.0, 8.6, 1.0, 0, "B"),
            ("J1 DYNAMO   J5 LIGHT in series (cut JP2)", 36.0, 12.0, 0.9, 0, "B"),
            ("protected 18650 only   GPIO6 = light priority", 36.0, 14.0, 0.9, 0, "B"),
            ("github.com/wirscheundwolde/DynaCam", 36.0, 17.0, 0.9, 0, "B"),
            ("JLCJLCJLCJLC", 36.0, 38.5, 0.9, 0, "B")]
    ANT = (52.5, 0, W, 7.4)   # antenna keepout: no copper on any layer under/around the module antenna
    for p in P:
        if p["ref"] == "BT1":
            p.update(sym="Connector:Conn_01x02_Pin",
                     fp="Connector_Wire:SolderWire-0.5sqmm_1x02_P4.6mm_D0.9mm_OD2.1mm",
                     val="Battery +/- (protected 18650 leads)", lcsc="", pins={"1": "VBAT", "2": "GND"}, side="F")
        x, y, r = L[p["ref"]]
        p.update(at=(x, y), rot=r, near=None)

# ======================================================================= tube variant (v0.3)
# Long narrow board for the bike-light-style tube case: camera FPC at the front edge (x=0), USB-C + microSD side by
# side at the rear edge, side-actuated SAVE/RST buttons on one long edge, ESP32-S3-WROOM-1U with an external FPC
# antenna (stuck inside the front cap), dynamo + light wired by a short harness to a 4-pin panel connector in the
# rear cap. Protected 18650 lies under the board. Small-package diodes / TVS.
if VARIANT == "tube":
    BOARD = (88.0, 28.0)
    W, H = BOARD
    HOLES = []
    LAYERS = 2
    P[:] = [p for p in P if p["ref"] not in ("C1", "C2", "JP1", "TP2", "J5")]
    next(p for p in P if p["ref"] == "U10")["pins"].pop("36")
    for p in P:
        for k, v in p["pins"].items():
            if v == "AC1":
                p["pins"][k] = "DYN_A"
    by = {p["ref"]: p for p in P}
    for r in ("D1", "D2", "D3", "D4", "D5", "D9", "D11"):   # SS34 (SMA) -> B5819W (SOD-123, basic), 1 A / 40 V
        by[r].update(sym="dyn:B5819W_C8598", fp="dyn:SOD-123_L2.7-W1.6-LS3.7-RD-1", val="B5819W", lcsc="C8598")
    by["D6"].update(sym="dyn:SMF6.5CA_C19077501", fp="dyn:SOD-123FL_L2.7-W1.8-LS3.8-BI", val="SMF6.5CA",
                    lcsc="C19077501")
    by["U10"].update(sym="dyn:ESP32-S3-WROOM-1U-N16R8", fp="dyn:WIRELM-SMD_ESP32-S3-WROOM-1U",
                     val="ESP32-S3-WROOM-1U-N16R8 (U.FL)", lcsc="C3013946")
    for r, n in (("SW2", "EN"), ("SW3", "BOOT")):      # right-angle (side-push) tact switch at the board edge
        by[r].update(sym="dyn:TS24CA", fp="dyn:SW-SMD_2P-TS24CA", lcsc="C393942", pins={"1": n, "2": "GND"})
    by["D10"].update(fp="LED_SMD:LED_0603_1608Metric", val="red", lcsc="C2286")
    # one 4-wire harness to the rear-cap panel connector: 1 dynamo, 2 dynamo return, 3 light, 4 light return
    by["J1"].update(sym="Connector:Conn_01x04_Pin", fp="Connector_Wire:SolderWire-0.25sqmm_1x04_P4.2mm_D0.65mm_OD1.7mm",
                    val="Harness: DYN, DYN_RET, LIGHT, LIGHT_RET", lcsc="",
                    pins={"1": "DYN_A", "2": "DYN_RET", "3": "DYN_B", "4": "DYN_RET"})
    by["BT1"].update(sym="Connector:Conn_01x02_Pin", fp="Connector_Wire:SolderWire-0.5sqmm_1x02_P4.6mm_D0.9mm_OD2.1mm",
                     val="Battery +/- (protected 18650 leads)", lcsc="", pins={"1": "VBAT", "2": "GND"}, side="F")
    L = {
        # edges: camera FPC front, SD + USB-C rear, module behind the camera block
        "J3": (4.4, 14.0, 270), "U10": (25.0, 10.5, 0), "J4": (W - 8.5, 8.8, 90), "J2": (W - 4.7, 22.75, 90),
        "SW2": (19.0, H - 2.13, 180), "SW3": (30.0, H - 2.13, 180),
        # top-left corner + strip between FPC and module top (camera routes start below y 7.5): 2V8 LDO, camera passives
        "U8": (3.0, 2.6, 0), "C19": (5.6, 2.1, 90), "C20": (7.5, 2.1, 90), "R42": (9.3, 2.1, 90), "R43": (11.1, 2.1, 90),
        "C22": (12.9, 2.1, 90), "C23": (14.7, 2.1, 90),
        "R27": (7.5, 5.6, 90), "R28": (9.3, 5.6, 90), "R30": (11.1, 5.6, 90), "C27": (12.9, 5.6, 90), "C28": (14.7, 5.6, 90),
        # bottom-left corner: 1V2 LDO
        "U9": (3.0, 25.5, 0), "C21": (5.6, 25.5, 90), "C31": (7.4, 25.5, 90), "R44": (9.2, 25.5, 90),
        "R45": (11.0, 25.5, 90), "R46": (12.8, 25.5, 90),
        # under the module: keep y 20..24 free for the camera bus; buttons + EN RC + pull-ups at the edge
        "R21": (14.8, 25.5, 90), "C24": (22.4, 25.5, 90), "R13": (24.2, 25.5, 90), "R14": (26.0, 25.5, 90),
        "TP1": (34.0, 25.8, 0), "TP3": (34.0, 22.8, 0),
        # charger
        "Q2": (38.4, 2.0, 0), "R9": (38.4, 4.6, 0), "R11": (38.4, 6.3, 0), "R8": (38.4, 8.0, 0),
        "U3": (43.6, 4.6, 0), "C9": (41.4, 10.4, 0), "C10": (45.4, 10.4, 0),
        "R15": (38.0, 13.4, 90), "R16": (39.8, 13.4, 90), "TH1": (46.6, 14.4, 90),
        # 3V3 LDO
        "C16": (37.4, 17.0, 90), "U7": (40.4, 17.0, 0), "C17": (43.5, 17.0, 90), "R40": (39.5, 20.2, 90),
        "R41": (41.3, 20.2, 90),
        # battery/VIN sense
        "R22": (37.2, 24.6, 90), "R23": (39.0, 24.6, 90), "C25": (40.8, 24.6, 90), "R24": (42.6, 24.6, 90),
        "R25": (44.4, 24.6, 90), "C26": (46.2, 24.6, 90),
        # dynamo: harness pads, bridge, shunt, clamp
        "J1": (50.5, 2.2, 0), "JP2": (61.0, 5.3, 0),
        "D1": (50.0, 8.2, 270), "D3": (52.4, 8.2, 270), "D4": (54.8, 8.2, 270), "D2": (57.2, 8.2, 270),
        "D5": (59.6, 8.8, 270), "D6": (61.8, 8.8, 270), "Q1": (64.8, 9.0, 0),
        "C3": (60.2, 13.6, 90), "C4": (62.2, 13.6, 90), "C5": (64.2, 13.6, 90),
        "U2": (53.0, 16.2, 0), "U1": (57.4, 14.6, 0), "R3": (57.4, 17.4, 0), "C6": (48.6, 15.0, 90),
        "R7": (49.6, 21.8, 90), "R6": (51.4, 21.8, 90), "R4": (53.2, 21.8, 90), "R5": (55.0, 21.8, 90),
        "D12": (57.0, 21.8, 270), "R50": (58.8, 21.8, 90),
        "BT1": (50.5, 25.6, 0),
        # USB power path
        "D11": (63.6, 17.6, 0), "D9": (63.6, 20.0, 0), "Q4": (63.6, 22.8, 0), "R19": (63.6, 25.6, 0),
        # rear: SD support column, LED, CC
        "R31": (71.0, 1.2, 0), "R32": (71.0, 2.9, 0), "R33": (71.0, 4.6, 0), "R34": (71.0, 6.3, 0), "R35": (71.0, 8.0, 0),
        "R47": (71.0, 9.7, 0), "C30": (71.0, 11.4, 0), "C29": (71.0, 13.3, 0), "Q5": (71.0, 16.2, 0),
        "D10": (74.0, 27.0, 0), "R20": (74.0, 25.3, 0),
        "R17": (75.6, 23.0, 90), "R18": (77.4, 23.0, 90),
    }
    CORNER_R = 1.5
    REFS_ON_FAB = True
    STACKUP_COLORS = {"mask": "Black", "silk": "White"}
    ANT = None     # WROOM-1U: antenna is external (U.FL), no on-board keepout
    SILK = [("DynaCam v0.3", 41.6, 27.1, 0.9),
            ("DYN", 52.6, 2.2, 0.8), ("LT", 61.0, 2.2, 0.8),
            ("+  BAT  -", 52.8, 23.6, 0.8), ("RST", 19.0, 23.9, 0.8), ("SAVE", 30.0, 23.9, 0.8),
            ("CAM", 1.0, 14.0, 0.8, 90),
            ("3V3", 40.4, 15.2, 0.8),
            ("DynaCam v0.3 tube", 44.0, 6.0, 1.4, 0, "B"),
            ("dynamo-powered bicycle dashcam", 44.0, 8.6, 1.0, 0, "B"),
            ("harness: 1 DYN  2 DYN-RET  3 LIGHT  4 LIGHT-RET", 44.0, 12.0, 0.8, 0, "B"),
            ("light in series: cut JP2   protected 18650 only", 44.0, 13.8, 0.8, 0, "B"),
            ("github.com/wirscheundwolde/DynaCam", 44.0, 16.8, 0.9, 0, "B"),
            ("JLCJLCJLCJLC", 44.0, 22.0, 0.9, 0, "B")]
    for p in P:
        x, y, r = L[p["ref"]]
        p.update(at=(x, y), rot=r, near=None)
