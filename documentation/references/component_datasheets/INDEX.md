# Datasheets of the board components

File names are `Manufacturer_Part.pdf`; each PDF title reads `Manufacturer — Part — description`.

PDF files in this folder. Family datasheets cover several BOM references. The files come from the manufacturer websites or, when the site blocks automatic download, from a copy hosted by a distributor (Farnell, TTI, etc.): check the revision before relying on it for a critical value.

## Downloaded

| File | Board components |
|---|---|
| TI_TPS7A2601 | U7 (5 V LDO) |
| TI_TPS259630 (TPS25963x document) | U83, U84, U85 (eFuses) |
| TI_TPS3808 | U18, U44, U45 |
| TI_TPS3700, TI_TPS3702 | U65, U63/U64 |
| TI_TPS3430 | U43 (watchdog) |
| TI_REF3030 (REF30xx) | U30, U38 |
| TI_OPA810, TI_TLV3502, TI_DAC80504, TI_TMUX1136 | U12, U13/U14/U33, U17, U77 |
| TI_SN74… (AHCT1G08, AHCT1G14, AHCT14, HC04/14/21/32/74, CD74HC30, LVC1G04/07/08/11/14/17/86/175, LVC2G04/14/17/86, LVC32A) | logic gates U27, U31, U47, U53, U58, U66, U74–U82, U92–U97, U101–U107 |
| Microchip_MIC5239 | U1 (3.3 V) |
| Microchip_MCP3208, Microchip_MCP6004 | U28, U29 |
| ADI_ADL5511 | U8, U9 (RMS detectors) |
| ST_STGAP2S | U86, U89, U99 (gate drivers) |
| Murata_MEJ1 | U87, U90, U100 (isolated converters) |
| TRACO_TSR1 | U80 (6.5 V) |
| Infineon_IPA60R360P7 | Q2, Q3, Q4, Q5, Q7, Q8 |
| Diodes_DMN3404L, Diodes_DMP3099L, Diodes_1N4148WS | Q1, Q6, D1/D2 |
| Vishay_BAT54WS, Vishay_BZT52C | D3, D7/D8/D11/D10 |
| Toshiba_TLP291 | U88, U91, … (optocouplers) |
| Panasonic_AQZ19 (AQZ19x series) | U4 |
| Panasonic_EEU-FC (FC and FC-A series) | C168, C170, C172 (EEUFC1C470H) |
| Littelfuse_1206L_PTC | F1 |
| Kingbright_L-7113SEC-J3, Kingbright_L-53LYD | D15, D16 |
| Omron_B3F, JST_XH, CUI_PJ-102AH, Bourns_3296, Bourns_CRT | SW2, J30, J29, RV1, R12… (CRT0603) |
| Samtec_SSW, AmphenolLTW_M8S_drawing, AmphenolLTW_M_series_catalogue | J14/J15, J27 |
| Yageo_RC_L_series, Yageo_CC_series | RC0603… resistors, CC0603 capacitors |
| KEMET_C0603_X7R | KEMET C0603 X7R capacitors (datasheet of one part of the same family) |

| File | Board components |
|---|---|
| ADI_LTC6993 | U46 (LTC6993-2) |
| ST_1.5KE | D4 (1.5KE200CA) |
| PhoenixContact_1715721 | J4 (MKDS 1,5/2-5,08) |
| Amphenol_132289, Amphenol_B6252HB-NPP3G-50 | J1/J2… (SMA 132289), J6… (BNC B6252HB) |
| AmphenolLTW_8P-03PMMS-SF7001 | M8 panel socket (SHUTDOWN), Amphenol LTW drawing |
| Wurth_61300211121, Wurth_61300311121, Wurth_61300611121, Wurth_61301011121, Wurth_61302021121, Wurth_61303221121, Wurth_430476085716 | Wurth: J10/J11, J13, J16, J20, J9, J5, SW1 |
| Yageo_RT0603BRD0710KL, Yageo_AC0603FRE0710KL | Yageo RT0603 and AC0603 resistors |
| Murata_GRM188R61C475KAAJD | C6 and Murata GRM188 X5R/X7R capacitors |
| TDK_C_series_MLCC | C series capacitors (C0603…C2012, TDK) |
| Multicomp_MCPMR02 | R174 (Multicomp Pro MCPMR02, 4.7 Ω 2 W) |
| PhoenixContact_1711725 | Phoenix MKDS 3 terminal block 1711725 |
| Vishay_1.5KE | 1.5KE TVS family (Vishay) |
| Kingbright_L-7113ZGCK | D14 (Kingbright L-7113ZGCK) |

## Still missing

| Component | Where to get it |
|---|---|
| SMBJ15A (D9) | https://www.littelfuse.com (SMBJ series) |
| Panasonic AQY212GS (U106). The file Panasonic_AQY212GS.pdf is the datasheet of another part: do not use it | https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqy212gs |
| Yageo MFR-25 (R195–R197) | https://www.yageo.com (MFR series) |
| Phoenix 1727010 (J18, J19) | https://www.phoenixcontact.com/us/products/1727010/pdf |
| Murata GRM31CR71E106KA12L, GRM1885C1H… (C0G), GRM188R61E225KA12D | https://www.murata.com (Product search, full part number) |
| KEMET C0603 C0G (C182, C184), C0805C334K5RACTU (C5) | https://www.kemet.com (search by part number) |
| Panasonic EEUFC1C470H (C168, C170, C172) | https://www.newark.com/panasonic/eeufc1c470h/cap-alu-elec-47uf-16v-radial/dp/39AM8708 |
| Pro Signal PSG91878 (D17) | https://www.farnell.com (search for PSG91878) |
