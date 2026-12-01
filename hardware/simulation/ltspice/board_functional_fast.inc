* Auto-generated from current KiCad XML. Do not edit; rebuild from tools/build_full_card_spice.py.
* C1: 10uF | schematic passive
C1 V12 0 10u
* C2: 100nF | schematic passive
C2 V12 0 100n
* C5: 330nF | schematic passive
C5 V12 0 330n
* C6: 100nF | schematic passive
C6 V3V3 0 100n
* C12: 2.2uF >=25V | schematic passive
C12 V12 0 2.2u
* C13: 4.7uF >=16V | schematic passive
C13 V5 0 4.7u
* C16: 10uF | schematic passive
C16 V5 0 10u
* C17: 100nF | schematic passive
C17 V5 0 100n
* C137: 1uF >=25V | schematic passive
C137 Net__U62_C___e1e9b23b Net__U62_C___b411bd95 1u
* C138: 10uF >=25V | schematic passive
C138 V12 0 10u
* C139: 10uF >=25V | schematic passive
C139 0 NEG12 10u
* J4: Screw_Terminal_01x02 | ideal terminals
* J5: STM32_interface | ideal terminals
* J9: Conn_02x10_Odd_Even | ideal terminals
* R3: 10k | schematic passive
R3 WD 0 10k
* R4: 10k | schematic passive
R4 Out 0 10k
* R5: 10k | schematic passive
R5 RESERVED_RESET 0 10k
* R138: 30.3k | schematic passive
R138 V5 REG5_FB 30.3k
* R139: 10k | schematic passive
R139 REG5_FB 0 10k
* U1: UA78M33QDCYRQ1 | functional regulator
XU1 V12 0 V3V3 SIM_LDO33
* U7: TPS7A2601DRVR | functional feedback regulator
XU7 V5 REG5_FB unconnected__U7_PG_Pad3__a2666d0b V12 0 V12 0 SIM_LDO5
* U62: LTC3261EMSE#PBF | functional average charge pump
XU62 unconnected__U62_NC_Pad1__5b1e907b 0 unconnected__U62_NC_Pad3__dcebb267 NEG12 Net__U62_C___b411bd95 unconnected__U62_NC_Pad6__54261ae2 unconnected__U62_NC_Pad7__44e8979b Net__U62_C___e1e9b23b V12 V12 0 unconnected__U62_NC_Pad12__ee3fb7f1 0 SIM_PUMP
* C3: 100pF | schematic passive
C3 Analog1 0 100p
* C4: 100pF | schematic passive
C4 Analog2 0 100p
* C18: 100nF | schematic passive
C18 RF_J1 Net__U8_RFIN__c0ab860f 100n
* C19: 1nF | schematic passive
C19 0 Net__U8_FLT1__7ba49526 1n
* C20: 100nF | schematic passive
C20 RF_J2 Net__U9_RFIN__df09389e 100n
* C21: 1nF | schematic passive
C21 0 Net__U9_FLT1__fb0493f8 1n
* C22: 22nF | schematic passive
C22 Net__U8_FLT4__877155f0 V5 22n
* C23: 22nF | schematic passive
C23 Net__U9_FLT4__4cd3eb6d V5 22n
* C24: 8.2nF | schematic passive
C24 V5 Net__U8_FLT3__459b6c2f 8.2n
* C25: 4.7nF | schematic passive
C25 Net__U9_FLT2__26331f19 V5 4.7n
* C26: 4.7nF | schematic passive
C26 Net__U8_FLT2__71d4a723 V5 4.7n
* C27: 8.2nF | schematic passive
C27 V5 Net__U9_FLT3__202f1adf 8.2n
* C28: 100nF | schematic passive
C28 0 V5 100n
* C29: 100nF | schematic passive
C29 0 V5 100n
* C30: 1uF | schematic passive
C30 0 V5 1u
* C31: 1uF | schematic passive
C31 0 V5 1u
* C114: 100nF | schematic passive
C114 V3V3 0 100n
* C127: 100nF | schematic passive
C127 V12 0 100n
* C128: 10uF FILM 5% | schematic passive
C128 Net__U61B____466700c2 0 {10u*(1+C_MEAN_ERR)}
* C129: 100nF | schematic passive
C129 V3V3 0 100n
* C130: 100nF | schematic passive
C130 V5 0 100n
* C131: 100nF | schematic passive
C131 NEG12 0 100n
* C132: 100nF | schematic passive
C132 V12 0 100n
* C133: 100nF | schematic passive
C133 NEG12 0 100n
* C140: 8.2nF | schematic passive
C140 V5 Net__U67_FLT3__6ba5cccf 8.2n
* C141: 100nF | schematic passive
C141 0 V5 100n
* C142: 1uF | schematic passive
C142 0 V5 1u
* C143: 4.7nF | schematic passive
C143 Net__U67_FLT2__e4a59ef6 V5 4.7n
* C144: 1nF | schematic passive
C144 0 Net__U67_FLT1__bd5e3c68 1n
* C145: 22nF | schematic passive
C145 Net__U67_FLT4__c71a4a87 V5 22n
* C146: 100nF | schematic passive
C146 RF_J1 Net__U67_RFIN__bb1f7828 100n
* C147: 100nF | schematic passive
C147 V3V3 0 100n
* C148: 100nF | schematic passive
C148 V3V3 0 100n
* C149: 100nF | schematic passive
C149 V12 0 100n
* C150: 100nF | schematic passive
C150 NEG12 0 100n
* C151: 10uF FILM 5% | schematic passive
C151 Net__U71B____4103b248 0 10u
* C152: 100nF | schematic passive
C152 V12 0 100n
* C153: 100nF | schematic passive
C153 NEG12 0 100n
* D3: BAV199,215 | generic low-leak diode proxy
DD3A 0 AVG_J1_POWER SIMLOWLEAK
DD3B AVG_J1_POWER V3V3 SIMLOWLEAK
* D4: BAV199,215 | generic low-leak diode proxy
DD4A 0 AVG_B_POWER SIMLOWLEAK
DD4B AVG_B_POWER V3V3 SIMLOWLEAK
* J1: Conn_Coaxial | ideal terminals
* J2: Conn_Coaxial | ideal terminals
* J10: AnalogTP | ideal terminals
* J11: AnalogTP | ideal terminals
* R1: 10k | schematic passive
R1 VRMS_J1_RAW Analog1 10k
* R2: 10k | schematic passive
R2 Net__J11_Pin_1__466ae32b Analog2 10k
* R6: 75 | schematic passive
R6 RF_J1 0 75
* R7: 75 | schematic passive
R7 RF_J2 0 75
* R8: 20k | schematic passive
R8 Analog1 0 20k
* R9: 20k | schematic passive
R9 Analog2 0 20k
* R128: 100k | schematic passive
R128 HW_REF2V5 Net__U61A____3c4d4fcc 100k
* R129: 100k | schematic passive
R129 Net__U61A____3c4d4fcc AVG_NEG_BIAS 100k
* R130: 21.5k | schematic passive
R130 HW_REF2V5 AVG_RANGE_LIMIT 21.5k
* R131: 10k | schematic passive
R131 AVG_RANGE_LIMIT 0 10k
* R132: 10k | schematic passive
R132 V3V3 DAC_AVG_CS_N 10k
* R133: 2.49k | schematic passive
R133 DAC_AVG_RAW AVG_J1_LIMIT 2.49k
* R134: 10k | schematic passive
R134 HW_REF2V5 AVG_J1_LIMIT 10k
* R135: 1k | schematic passive
R135 AVG_J1_LIMIT 0 1k
* R140: 1M | schematic passive
R140 AVG_J1_SQUARE Net__U61B____466700c2 {1Meg*(1+R_MEAN_ERR)}
* R141: 10k | schematic passive
R141 Net__U61B____f545d186 AVG_J1_POWER_BUFFER 10k
* R142: 100k | schematic passive
R142 AVG_NEG_BIAS Net__U61B____f545d186 100k
* R143: 47k | schematic passive
R143 AVG_J1_POWER_BUFFER AVG_J1_POWER 47k
* R144: 10k | schematic passive
R144 HW_REF2V5 NEG12_SENSE 10k
* R145: 60.4k | schematic passive
R145 NEG12_SENSE NEG12 60.4k
* R154: 21.5k | schematic passive
R154 HW_REF2V5 AVG_B_RANGE_LIMIT 21.5k
* R155: 10k | schematic passive
R155 AVG_B_RANGE_LIMIT 0 10k
* R156: 10k | schematic passive
R156 V3V3 DAC_AVG_CS_N 10k
* R157: 2.49k | schematic passive
R157 DAC_AVG_B_RAW AVG_B_LIMIT 2.49k
* R158: 10k | schematic passive
R158 HW_REF2V5 AVG_B_LIMIT 10k
* R159: 1k | schematic passive
R159 AVG_B_LIMIT 0 1k
* R160: 100k | schematic passive
R160 HW_REF2V5 Net__U71A____1aba8833 100k
* R161: 100k | schematic passive
R161 Net__U71A____1aba8833 AVG_B_NEG_BIAS 100k
* R162: 1M | schematic passive
R162 AVG_B_SQUARE Net__U71B____4103b248 1Meg
* R163: 10k | schematic passive
R163 Net__U71B____32e4aa7a AVG_B_POWER_BUFFER 10k
* R164: 100k | schematic passive
R164 AVG_B_NEG_BIAS Net__U71B____32e4aa7a 100k
* R165: 47k | schematic passive
R165 AVG_B_POWER_BUFFER AVG_B_POWER 47k
* R166: 10k | schematic passive
R166 HW_REF2V5 NEG12_B_SENSE 10k
* R167: 60.4k | schematic passive
R167 NEG12_B_SENSE NEG12 60.4k
* R168: 10k | schematic passive
R168 ZERO_A_WIPER ZERO_A 10k
* R169: 332 | schematic passive
R169 ZERO_A 0 332
* R170: 10k | schematic passive
R170 ZERO_B_WIPER ZERO_B 10k
* R171: 332 | schematic passive
R171 ZERO_B 0 332
* R172: 10k | schematic passive
R172 RMS_NULL_A_WIPER RMS_NULL_A 10k
* R173: 332 | schematic passive
R173 RMS_NULL_A 0 332
* R174: 10k | schematic passive
R174 RMS_NULL_B_WIPER RMS_NULL_B 10k
* R175: 332 | schematic passive
R175 RMS_NULL_B 0 332
* RV1: 10k MULTITURN | physical zero-trim potentiometer
RV1A HW_REF2V5 ZERO_A_WIPER {10k*TRIM_1}
RV1B ZERO_A_WIPER AVG_NEG_BIAS {10k*(1-TRIM_1)}
* RV2: 10k MULTITURN | physical zero-trim potentiometer
RV2A HW_REF2V5 ZERO_B_WIPER {10k*TRIM_2}
RV2B ZERO_B_WIPER AVG_B_NEG_BIAS {10k*(1-TRIM_2)}
* RV3: 10k MULTITURN | physical zero-trim potentiometer
RV3A HW_REF2V5 RMS_NULL_A_WIPER {10k*TRIM_3}
RV3B RMS_NULL_A_WIPER 0 {10k*(1-TRIM_3)}
* RV4: 10k MULTITURN | physical zero-trim potentiometer
RV4A HW_REF2V5 RMS_NULL_B_WIPER {10k*TRIM_4}
RV4B RMS_NULL_B_WIPER 0 {10k*(1-TRIM_4)}
* TP11: Analog1 | ideal terminals
* TP12: Analog2 | ideal terminals
* TP31: AVG_J1_SQUARE | ideal terminals
* TP32: AVG_J1_POWER_BUFFER | ideal terminals
* TP33: AVG_B_SQUARE | ideal terminals
* TP34: AVG_B_POWER_BUFFER | ideal terminals
* U8: ADL5511ACPZ-R7 | behavioral RMS detector
XU8 Net__U8_FLT3__459b6c2f Net__U8_RFIN__c0ab860f Net__U8_FLT1__7ba49526 RF_RMS_EN5V 0 unconnected__U8_NC_Pad6__700ff251 unconnected__U8_NC_Pad7__c268aec5 unconnected__U8_NC_Pad8__a71e02b3 unconnected__U8_EREF_Pad9__fe5d1b7f unconnected__U8_VENV_Pad10__57ae3e96 VRMS_J1_RAW unconnected__U8_NC_Pad12__e9dfa2b8 unconnected__U8_NC_Pad13__753ab15f Net__U8_FLT4__877155f0 V5 Net__U8_FLT2__71d4a723 0 SIM_ADL PORT=1
* U9: ADL5511ACPZ-R7 | behavioral RMS detector
XU9 Net__U9_FLT3__202f1adf Net__U9_RFIN__df09389e Net__U9_FLT1__fb0493f8 RF_RMS_EN5V 0 unconnected__U9_NC_Pad6__feb7bbf9 unconnected__U9_NC_Pad7__94023962 unconnected__U9_NC_Pad8__348ab422 unconnected__U9_EREF_Pad9__90f5f689 unconnected__U9_VENV_Pad10__3c4996ec Net__J11_Pin_1__466ae32b unconnected__U9_NC_Pad12__bd7ce5c1 unconnected__U9_NC_Pad13__58ef91b9 Net__U9_FLT4__4cd3eb6d V5 Net__U9_FLT2__26331f19 0 SIM_ADL PORT=2
* U51: TLV9032DR | functional comparator
XU51_1 AVG_J1_LIMIT AVG_J1_POWER V3V3 0 AVG_A_OK SIM_COMP TD=100n HYS=0
XU51_7 NEG12_SENSE AVG_RANGE_LIMIT V3V3 0 AVG_A_RANGE_TRIP SIM_COMP TD=100n HYS=0
* U59: AD734BNZ | functional configured multiplier
XU59 VRMS_J1_RAW RMS_NULL_A 0 0 0 VRMS_J1_RAW RMS_NULL_A NEG12 unconnected__U59_ER_Pad9__faee46f8 ZERO_A AVG_J1_SQUARE AVG_J1_SQUARE unconnected__U59_DD_Pad13__bf2f4f6d V12 SIM_AD734
* U60: MCP4921-ESN | functional DAC with external committed-code stimuli
XU60 V3V3 DAC_AVG_CS_N SPI2_SCK SPI2_MOSI 0 HW_REF2V5 0 DAC_AVG_RAW SIM_AVG_PRESET
* U61: OPA2192ID | functional reduced OPA2192
XU61A 0 Net__U61A____3c4d4fcc V12 NEG12 AVG_NEG_BIAS SIM_AMP GBW=10Meg SR=20Meg RO=20
XU61B Net__U61B____466700c2 Net__U61B____f545d186 V12 NEG12 AVG_J1_POWER_BUFFER SIM_AMP GBW=10Meg SR=20Meg RO=20
* U66: SN74AHCT1G14DBVR | functional powered logic
XU66 PWR5_OK_N 0 0 RF_RMS_EN5V V5 0 SIM_GATE_3 HYS=.1
* U67: ADL5511ACPZ-R7 | behavioral RMS detector
XU67 Net__U67_FLT3__6ba5cccf Net__U67_RFIN__bb1f7828 Net__U67_FLT1__bd5e3c68 RF_RMS_EN5V 0 unconnected__U67_NC_Pad6__04a4d01e unconnected__U67_NC_Pad7__8ec28964 unconnected__U67_NC_Pad8__00172b60 unconnected__U67_EREF_Pad9__e0339c87 unconnected__U67_VENV_Pad10__a17e144a VRMS_J1_B_RAW unconnected__U67_NC_Pad12__232a95f7 unconnected__U67_NC_Pad13__6e4d1733 Net__U67_FLT4__c71a4a87 V5 Net__U67_FLT2__e4a59ef6 0 SIM_ADL PORT=3
* U68: TLV9032DR | functional comparator
XU68_1 AVG_B_LIMIT AVG_B_POWER V3V3 0 AVG_B_OK SIM_COMP TD=100n HYS=0
XU68_7 NEG12_B_SENSE AVG_B_RANGE_LIMIT V3V3 0 AVG_B_RANGE_TRIP SIM_COMP TD=100n HYS=0
* U69: MCP4921-ESN | functional DAC with external committed-code stimuli
XU69 V3V3 DAC_AVG_CS_N SPI2_SCK SPI2_MOSI 0 HW_REF2V5 0 DAC_AVG_B_RAW SIM_AVG_PRESET
* U70: AD734BNZ | functional configured multiplier
XU70 VRMS_J1_B_RAW RMS_NULL_B 0 0 0 VRMS_J1_B_RAW RMS_NULL_B NEG12 unconnected__U70_ER_Pad9__f9ee26e3 ZERO_B AVG_B_SQUARE AVG_B_SQUARE unconnected__U70_DD_Pad13__33a00bfc V12 SIM_AD734
* U71: OPA2192ID | functional reduced OPA2192
XU71A 0 Net__U71A____1aba8833 V12 NEG12 AVG_B_NEG_BIAS SIM_AMP GBW=10Meg SR=20Meg RO=20
XU71B Net__U71B____4103b248 Net__U71B____32e4aa7a V12 NEG12 AVG_B_POWER_BUFFER SIM_AMP GBW=10Meg SR=20Meg RO=20
* C32: 100nF | schematic passive
C32 V5 0 100n
* C33: 100nF | schematic passive
C33 V3V3 0 100n
* C34: 100nF | schematic passive
C34 V3V3 0 100n
* C35: 1uF | schematic passive
C35 V5 0 1u
* C36: 1uF | schematic passive
C36 V3V3 0 1u
* C37: 1uF | schematic passive
C37 V3V3 0 1u
* C38: 100nF | schematic passive
C38 V3V3 0 100n
* C39: 100nF | schematic passive
C39 V3V3 0 100n
* C40: 100nF | schematic passive
C40 RF_J1 Net__C40_Pad2__88476e95 100n
* C41: 100nF | schematic passive
C41 VBIAS_RF 0 100n
* C42: 1uF | schematic passive
C42 VBIAS_RF 0 1u
* C43: 100nF | schematic passive
C43 0 V3V3 100n
* C44: 100nF | schematic passive
C44 V5 0 100n
* C45: 1uF | schematic passive
C45 V5 0 1u
* C46: 1uF | schematic passive
C46 VREF_2V5 0 1u
* C47: 1nF | schematic passive
C47 V_OV_HI 0 1n
* C48: 1nF | schematic passive
C48 V_OV_LO 0 1n
* C49: 1nF | schematic passive
C49 V_DET_HI 0 1n
* C50: 1nF | schematic passive
C50 V_DET_LO 0 1n
* C81: 100nF | schematic passive
C81 RF_J2 Net__C81_Pad2__83fca9d6 100n
* C82: 100nF | schematic passive
C82 V5 0 100n
* C83: 1uF | schematic passive
C83 V5 0 1u
* C84: 100nF | schematic passive
C84 V3V3 0 100n
* C85: 1uF | schematic passive
C85 V3V3 0 1u
* C86: 100nF | schematic passive
C86 V3V3 0 100n
* C87: 100nF | schematic passive
C87 V3V3 0 100n
* C91: 1nF | schematic passive
C91 V_OV2_HI 0 1n
* C92: 1nF | schematic passive
C92 V_OV2_LO 0 1n
* C96: 100nF | schematic passive
C96 V5 0 100n
* C97: 1uF | schematic passive
C97 HW_REF2V5 0 1u
* J16: STM32_J2_LIMIT | ideal terminals
* R10: 47 | schematic passive
R10 RF_BUF RF_CMP 47
* R11: 8.87k | schematic passive
R11 Net__C40_Pad2__88476e95 RF_SENSE_BIASED 8.87k
* R12: 2.2k | schematic passive
R12 RF_SENSE_BIASED VBIAS_RF 2.2k
* R13: 10k | schematic passive
R13 HW_REF2V5 VBIAS_RF 10k
* R14: 10k | schematic passive
R14 VBIAS_RF 0 10k
* R15: 10k | schematic passive
R15 DAC_J1_HI V_OV_HI 10k
* R16: 10k | schematic passive
R16 DAC_J1_LO V_OV_LO 10k
* R17: 10k | schematic passive
R17 DAC_J2_HI V_OV2_HI 10k
* R18: 10k | schematic passive
R18 DAC_J2_LO V_OV2_LO 10k
* R28: 10k | schematic passive
R28 DAC_CS_N V3V3 10k
* R29: 10k | schematic passive
R29 DAC_LDAC_N V3V3 10k
* R30: 10k | schematic passive
R30 SPI2_SCK 0 10k
* R31: 10k | schematic passive
R31 SPI2_MOSI 0 10k
* R60: 8.87k | schematic passive
R60 Net__C81_Pad2__83fca9d6 RF2_SENSE_BIASED 8.87k
* R61: 2.2k | schematic passive
R61 RF2_SENSE_BIASED VBIAS_RF 2.2k
* R62: 47 | schematic passive
R62 RF2_BUF RF2_CMP 47
* R76: 4.99k | schematic passive
R76 HW_REF2V5 V_DET_HI 4.99k
* R77: 5.23k | schematic passive
R77 V_DET_HI 0 5.23k
* R78: 5.23k | schematic passive
R78 HW_REF2V5 V_DET_LO 5.23k
* R79: 4.99k | schematic passive
R79 V_DET_LO 0 4.99k
* R109: 1.91k | schematic passive
R109 HW_REF2V5 V_OV_HI 1.91k
* R110: 2k | schematic passive
R110 V_OV_HI 0 2k
* R111: 2k | schematic passive
R111 HW_REF2V5 V_OV_LO 2k
* R112: 1.91k | schematic passive
R112 V_OV_LO 0 1.91k
* R113: 10k | schematic passive
R113 RF_EVENTS RF_EVENTS_MON 10k
* R114: 1.91k | schematic passive
R114 HW_REF2V5 V_OV2_HI 1.91k
* R115: 2k | schematic passive
R115 V_OV2_HI 0 2k
* R116: 2k | schematic passive
R116 HW_REF2V5 V_OV2_LO 2k
* R117: 1.91k | schematic passive
R117 V_OV2_LO 0 1.91k
* R118: 47k | schematic passive
R118 OV2_TRIP OV2_TRIP_MON 47k
* R119: 47k | schematic passive
R119 OV_TRIP OV_TRIP_MON 47k
* TP1: V_OV_HI | ideal terminals
* TP2: V_OV_LO | ideal terminals
* TP3: V_DET_HI | ideal terminals
* TP4: V_DET_LO | ideal terminals
* TP5: VREF_2V5 | ideal terminals
* TP6: VBIAS_RF | ideal terminals
* TP13: RF_SENSE_BIASED | ideal terminals
* TP14: VBIAS_RF | ideal terminals
* TP15: OV_TRIP | ideal terminals
* TP27: V_OV2_HI | ideal terminals
* TP28: V_OV2_LO | ideal terminals
* TP29: RF2_CMP | ideal terminals
* TP30: OV2_TRIP | ideal terminals
* U12: OPA810xD | functional reduced OPA810
XU12 RF_SENSE_BIASED RF_BUF V5 0 RF_BUF SIM_AMP GBW=70Meg SR=200Meg RO=5
* U13: TLV3502AIDR | functional comparator
BU13_7_PK U13_7_PK 0 V=V(VBIAS_RF)+1*0.1987353206865402*V(ENV1)
XU13_7 U13_7_PK V_OV_HI V3V3 0 Net__U13_OUT_A__94dac3ab SIM_COMP TD=4.5n HYS=.006
BU13_6_PK U13_6_PK 0 V=V(VBIAS_RF)+-1*0.1987353206865402*V(ENV1)
XU13_6 V_OV_LO U13_6_PK V3V3 0 Net__U13_OUT_B__b262857e SIM_COMP TD=4.5n HYS=.006
* U14: TLV3502AIDR | functional comparator
BU14_7_PK U14_7_PK 0 V=V(VBIAS_RF)+1*0.1987353206865402*V(ENV1)
XU14_7 U14_7_PK V_DET_HI V3V3 0 Net__U14_OUT_A__c3daf716 SIM_COMP TD=4.5n HYS=.006
BU14_6_PK U14_6_PK 0 V=V(VBIAS_RF)+-1*0.1987353206865402*V(ENV1)
XU14_6 V_DET_LO U14_6_PK V3V3 0 Net__U14_OUT_B__88b5372b SIM_COMP TD=4.5n HYS=.006
* U17: DAC80504RTER | functional DAC with external committed-code stimuli
XU17 VREF_2V5 DAC_J1_HI DAC_J1_LO DAC_J2_HI DAC_J2_LO 0 V5 V3V3 0 V3V3 DAC_LDAC_N DAC_CS_N SPI2_SCK SPI2_MOSI SPI2_MISO V3V3 0 SIM_DAC_PRESET
* U32: OPA810ID | functional reduced OPA810
XU32 RF2_SENSE_BIASED RF2_BUF V5 0 RF2_BUF SIM_AMP GBW=70Meg SR=200Meg RO=5
* U33: TLV3502AIDR | functional comparator
BU33_7_PK U33_7_PK 0 V=V(VBIAS_RF)+1*0.1987353206865402*V(ENV2)
XU33_7 U33_7_PK V_OV2_HI V3V3 0 Net__U33_OUT_A__6780cea2 SIM_COMP TD=4.5n HYS=.006
BU33_6_PK U33_6_PK 0 V=V(VBIAS_RF)+-1*0.1987353206865402*V(ENV2)
XU33_6 V_OV2_LO U33_6_PK V3V3 0 Net__U33_OUT_B__87c8d4c6 SIM_COMP TD=4.5n HYS=.006
* U38: REF3025AIDBZR | functional reference
XU38 V5 HW_REF2V5 0 SIM_REF VOLT=2.5
* U76: SN74LVC32ADR | functional powered logic
XU76_3 Net__U13_OUT_A__94dac3ab Net__U13_OUT_B__b262857e 0 OV1_TRIP V3V3 0 SIM_GATE_2 HYS=.15
XU76_6 Net__U14_OUT_A__c3daf716 Net__U14_OUT_B__88b5372b 0 RF_EVENTS V3V3 0 SIM_GATE_2 HYS=.15
XU76_8 Net__U33_OUT_A__6780cea2 Net__U33_OUT_B__87c8d4c6 0 OV2_TRIP V3V3 0 SIM_GATE_2 HYS=.15
XU76_11 OV1_TRIP OV2_TRIP 0 OV_TRIP V3V3 0 SIM_GATE_2 HYS=.15
* C51: 1nF | schematic passive
C51 U18_SENSE 0 1n
* C52: 33nF | schematic passive
C52 Net__U18_CT__ef128bc6 0 33n
* C53: 100nF | schematic passive
C53 V3V3 0 100n
* C102: 100nF | schematic passive
C102 V3V3 0 100n
* C103: 1nF | schematic passive
C103 U44_SENSE 0 1n
* C104: 100nF | schematic passive
C104 V3V3 0 100n
* C105: 10nF | schematic passive
C105 Net__U44_CT__8977cfca 0 10n
* C106: 1nF | schematic passive
C106 U45_SENSE 0 1n
* C107: 100nF | schematic passive
C107 V3V3 0 100n
* C108: 10nF | schematic passive
C108 Net__U45_CT__04f1dd65 0 10n
* C109: 100nF | schematic passive
C109 V3V3 0 100n
* C110: 100nF | schematic passive
C110 V3V3 0 100n
* C118: 100nF | schematic passive
C118 V3V3 0 100n
* C123: 100nF | schematic passive
C123 V3V3 0 100n
* C126: 1uF | schematic passive
C126 HW_ACK_RC 0 1u
* C134: 100nF | schematic passive
C134 V3V3 0 100n
* C135: 100nF | schematic passive
C135 V3V3 0 100n
* C136: 100nF | schematic passive
C136 V3V3 0 100n
* C156: 100nF | schematic passive
C156 V3V3 0 100n
* C157: 100nF | schematic passive
C157 V3V3 0 100n
* J17: CAL / NC INTERLOCK | ideal terminals
* Q1: AO3400A | generic MOSFET proxy
MQ1 SSR_RETURN Net__Q1_G__eb117b0b 0 0 SIMMOS
* R19: 100k | schematic passive
R19 V5 U18_SENSE 100k
* R20: 10k | schematic passive
R20 U18_SENSE 0 10k
* R21: 10k | schematic passive
R21 V3V3 PWR5_OK 10k
* R25: 10k | schematic passive
R25 STOP_N V3V3 10k
* R27: 10k | schematic passive
R27 CONFIG_VALID 0 10k
* R32: 10k | schematic passive
R32 ARMED 0 10k
* R33: 100 | schematic passive
R33 ARMED Net__Q1_G__eb117b0b 100
* R34: 10k | schematic passive
R34 Net__Q1_G__eb117b0b 0 10k
* R80: 10k | schematic passive
R80 Net__U43_CWD__0e9e3f87 V3V3 10k
* R81: 10k | schematic passive
R81 Net__U43_CRST__29323c69 V3V3 10k
* R82: 10k | schematic passive
R82 WD_OK V3V3 10k
* R83: 68.1k | schematic passive
R83 V3V3 U44_SENSE 68.1k
* R84: 10k | schematic passive
R84 U44_SENSE 0 10k
* R85: 48.7k | schematic passive
R85 HW_REF2V5 U45_SENSE 48.7k
* R86: 10k | schematic passive
R86 U45_SENSE 0 10k
* R87: 10k | schematic passive
R87 V3V3 HW_SUPPLY_OK 10k
* R88: 499k | schematic passive
R88 Net__U46_SET__ba3c5e37 0 499k
* R104: 10k | schematic passive
R104 HW_CAL_OK 0 10k
* R105: 10k | schematic passive
R105 Net__R105_Pad1__98b17dbb 0 10k
* R122: 47k | schematic passive
R122 WD_OK WD_OK_MON 47k
* R123: 47k | schematic passive
R123 RF_PRESENT RF_PRESENT_MON 47k
* R124: 22k | schematic passive
R124 Net__R105_Pad1__98b17dbb HW_ACK_RC 22k
* R125: 47k | schematic passive
R125 ARMED ARMED_MON 47k
* R127: 47k | schematic passive
R127 Blanking Blanking_MON 47k
* R146: 493 | schematic passive
R146 V5 PWR5_UV_SENSE 493
* R147: 1k | schematic passive
R147 PWR5_UV_SENSE 0 1k
* R148: 536 | schematic passive
R148 V5 PWR5_OV_SENSE 536
* R149: 1k | schematic passive
R149 PWR5_OV_SENSE 0 1k
* R150: 237k | schematic passive
R150 V12 RAW12_UV 237k
* R151: 10k | schematic passive
R151 RAW12_UV 0 10k
* R152: 352k | schematic passive
R152 V12 RAW12_OV 352k
* R153: 10k | schematic passive
R153 RAW12_OV 0 10k
* SW1: STOP / DESARMEMENT | functional switch
SSW1 STOP_N 0 STOP_CMD 0 SIMSW
* SW2: ACK PHYSIQUE | functional switch
SSW2 V3V3 Net__R105_Pad1__98b17dbb ACK_CMD 0 SIMSW
* TP7: ARMED | ideal terminals
* TP8: RF_PRESENT | ideal terminals
* TP9: CLEAR_N | ideal terminals
* TP10: GND | ideal terminals
* U18: TPS3808G01DBVR | functional supervisor
XU18 PWR5_OK 0 STOP_N Net__U18_CT__ef128bc6 U18_SENSE V3V3 SIM_3808
* U43: TPS3430WDRCR | functional window watchdog
XU43 V3V3 Net__U43_CWD__0e9e3f87 V3V3 Net__U43_CRST__29323c69 0 V3V3 WD WD_OK unconnected__U43_NC_Pad9__5dae7ba0 V3V3 0 SIM_WD
* U44: TPS3808G01DBVR | functional supervisor
XU44 HW_SUPPLY_OK 0 V3V3 Net__U44_CT__8977cfca U44_SENSE V3V3 SIM_3808
* U45: TPS3808G01DBVR | functional supervisor
XU45 HW_SUPPLY_OK 0 V3V3 Net__U45_CT__04f1dd65 U45_SENSE V3V3 SIM_3808
* U46: LTC6993IS6-2#TRMPBF | functional retriggerable one-shot
XU46 RF_EVENTS 0 Net__U46_SET__ba3c5e37 0 V3V3 RF_PRESENT SIM_6993
* U47: SN74HC32DR | functional powered logic
XU47_3 RF_PRESENT HW_GATE_ACTUAL 0 HW_RF_ACTIVITY V3V3 0 SIM_GATE_2 HYS=.15
XU47_6 Out HW_RF_ACTIVITY 0 HW_BUSY V3V3 0 SIM_GATE_2 HYS=.15
XU47_8 OV_TRIP HW_AVG_RANGE_TRIP 0 HW_OV_TRIP V3V3 0 SIM_GATE_2 HYS=.15
XU47_11 AVG_A_RANGE_TRIP AVG_B_RANGE_TRIP 0 HW_AVG_RANGE_TRIP V3V3 0 SIM_GATE_2 HYS=.15
* U53: SN74HC14DR | functional powered logic
XU53_2 HW_OV_TRIP 0 0 OV_OK V3V3 0 SIM_GATE_3 HYS=.15
XU53_4 HW_BUSY 0 0 HW_MASTER_D V3V3 0 SIM_GATE_3 HYS=.15
XU53_6 HW_ACK_RC 0 0 HW_ACK_N V3V3 0 SIM_GATE_3 HYS=.15
XU53_8 HW_ACK_N 0 0 HW_ACK V3V3 0 SIM_GATE_3 HYS=.15
XU53_10 PWR5_OK 0 0 PWR5_OK_N V3V3 0 SIM_GATE_3 HYS=.15
XU53_12 FAULT_ANY 0 0 CLEAR_N V3V3 0 SIM_GATE_3 HYS=.15
* U58: 74LVC1G175GW | functional powered flip-flop
XU58 HW_ACK 0 HW_MASTER_D ARMED V3V3 CLEAR_N SIM_FF INIT={WARM}
* U63: TPS3702AX33DDCR | functional precision window supervisor
XU63 STOP_N 0 PWR5_UV_SENSE V3V3 V3V3 unconnected__U63_OV_Pad6__5c7d8d84 SIM_3702
* U64: TPS3702AX33DDCR | functional precision window supervisor
XU64 unconnected__U64_UV_Pad1__6a07be75 0 PWR5_OV_SENSE V3V3 V3V3 STOP_N SIM_3702
* U65: TPS3700DDCR | functional window supervisor
XU65 STOP_N 0 RAW12_UV RAW12_OV V3V3 STOP_N SIM_3700
* U74: CD74HC30M | functional eight-input NAND
XU74 PWR5_OK HW_SUPPLY_OK WD_OK AVG_A_OK AVG_B_OK HW_CAL_OK OV_OK CONFIG_OK FAULT_ANY V3V3 0 SIM_NAND8
* U75: SN74HC21DR | functional dual four-input AND
XU75A CONFIG_VALID DAC_CS_N DAC_AVG_CS_N DAC_LDAC_N CONFIG_OK V3V3 0 SIM_AND4
XU75B ARMED Out WD_OK CLEAR_N Blanking V3V3 0 SIM_AND4
* C14: 10uF | schematic passive
C14 V5 0 10u
* C15: 100nF | schematic passive
C15 V5 0 100n
* C65: 100nF | schematic passive
C65 V5 0 100n
* D1: 1N4148WS | generic diode proxy
D1 SSR_RETURN V5 SIMD
* D2: 1N4148WS | generic diode proxy
D2 SSR_RETURN V5 SIMD
* J3: DE9_Socket | ideal terminals
* J6: Conn_Coaxial | ideal terminals
* J7: Conn_Coaxial | ideal terminals
* J8: DE9_Socket | ideal terminals
* J13: TOMCO_DB25_18_19_21 | ideal terminals
* R35: 33 | schematic passive
R35 TOMCO_GATE_DRV TXgateOut 33
* R36: 10k | schematic passive
R36 TXgateIn 0 10k
* R37: 10k | schematic passive
R37 TXgateOut 0 10k
* R38: 10k | schematic passive
R38 Blanking 0 10k
* R39: 1k | schematic passive
R39 TOMCO_SHUTDOWN_N TOMCO_GND 1k
* U4: 34.81.7.005.7048 | functional isolated contact
XU4 V5 SSR_RETURN TOMCO_AUX5 TOMCO_SHUTDOWN_N SIM_SSR
* U5: 34.81.7.005.7048 | functional isolated contact
XU5 V5 SSR_RETURN StatusIn StatusOut SIM_SSR
* U27: SN74AHCT1G08DBVR | functional powered logic
XU27 TXgateIn Blanking V5 TOMCO_GATE_DRV V5 0 SIM_GATE_1 HYS=.1
* C66: 1nF | schematic passive
C66 ADC_CH0 0 1n
* C67: 1nF | schematic passive
C67 ADC_CH1 0 1n
* C68: 100nF | schematic passive
C68 ADC_CH2 0 100n
* C69: 100nF | schematic passive
C69 ADC_CH3 0 100n
* C70: 100nF | schematic passive
C70 ADC_CH4 0 100n
* C71: 100nF | schematic passive
C71 ADC_CH5 0 100n
* C72: 100nF | schematic passive
C72 ADC_CH6 0 100n
* C73: 100nF | schematic passive
C73 ADC_CH7 0 100n
* C74: 100nF | schematic passive
C74 V3V3 0 100n
* C75: 1uF | schematic passive
C75 V3V3 0 1u
* C76: 1uF | schematic passive
C76 ADC_REF_3V 0 1u
* C77: 100nF | schematic passive
C77 0 V3V3 100n
* C78: 100nF | schematic passive
C78 V3V3 0 100n
* C79: 1uF | schematic passive
C79 V3V3 0 1u
* C80: 100nF | schematic passive
C80 V3V3 0 100n
* R40: 100 | schematic passive
R40 RMS_J1_BUFFER ADC_CH0 100
* R41: 100 | schematic passive
R41 RMS_J2_BUFFER ADC_CH1 100
* R42: 1k | schematic passive
R42 V_OV_HI ADC_CH2 1k
* R43: 1k | schematic passive
R43 V_OV_LO ADC_CH3 1k
* R44: 1k | schematic passive
R44 V_OV2_HI ADC_CH4 1k
* R45: 1k | schematic passive
R45 V_OV2_LO ADC_CH5 1k
* R46: 1k | schematic passive
R46 Net__U29C____47c99927 ADC_CH6 1k
* R47: 1k | schematic passive
R47 Net__U29D____ba61d15c ADC_CH7 1k
* R48: 10k | schematic passive
R48 V5 Net__U29C____ffb37f10 10k
* R49: 10k | schematic passive
R49 Net__U29C____ffb37f10 0 10k
* R50: 10k | schematic passive
R50 V3V3 Net__U29D____4346daf4 10k
* R51: 10k | schematic passive
R51 Net__U29D____4346daf4 0 10k
* R52: 10k | schematic passive
R52 ADC_CS_N V3V3 10k
* R53: 100 | schematic passive
R53 Net__U28_Dout__90652cdf SPI2_MISO 100
* R54: 1k | schematic passive
R54 TXgateIn Net__R54_Pad2__1d3b4114 1k
* R55: 1k | schematic passive
R55 TXgateOut Net__R55_Pad2__f60f7b5e 1k
* R56: 10k | schematic passive
R56 Net__R56_Pad1__8f063ae8 GATE_IN_MON 10k
* R57: 10k | schematic passive
R57 HW_GATE_ACTUAL GATE_OUT_MON 10k
* R58: 100k | schematic passive
R58 GATE_IN_MON 0 100k
* R59: 100k | schematic passive
R59 GATE_OUT_MON 0 100k
* R136: 1k | schematic passive
R136 RMS_J1_BUFFER Analog1_MCU 1k
* R137: 1k | schematic passive
R137 RMS_J2_BUFFER Analog2_MCU 1k
* TP16: ADC_REF_3V | ideal terminals
* TP17: ADC_CH0 | ideal terminals
* TP18: ADC_CH1 | ideal terminals
* TP19: ADC_CH2 | ideal terminals
* TP20: ADC_CH3 | ideal terminals
* TP21: ADC_CH4 | ideal terminals
* TP22: ADC_CH5 | ideal terminals
* TP23: ADC_CH6 | ideal terminals
* TP24: ADC_CH7 | ideal terminals
* TP25: GATE_IN_MON | ideal terminals
* TP26: GATE_OUT_MON | ideal terminals
* U28: MCP3208-CI/SL | functional ADC front end
XU28 ADC_CH0 ADC_CH1 ADC_CH2 ADC_CH3 ADC_CH4 ADC_CH5 ADC_CH6 ADC_CH7 0 ADC_CS_N SPI2_MOSI Net__U28_Dout__90652cdf SPI2_SCK 0 ADC_REF_3V V3V3 SIM_ADC
* U29: MCP6004-I/SL | functional MCP6004
XU291 Analog1 RMS_J1_BUFFER V3V3 0 RMS_J1_BUFFER SIM_AMP
XU297 Analog2 RMS_J2_BUFFER V3V3 0 RMS_J2_BUFFER SIM_AMP
XU298 Net__U29C____ffb37f10 Net__U29C____47c99927 V3V3 0 Net__U29C____47c99927 SIM_AMP
XU2914 Net__U29D____4346daf4 Net__U29D____ba61d15c V3V3 0 Net__U29D____ba61d15c SIM_AMP
* U30: REF3030AIDBZR | functional reference
XU30 V3V3 ADC_REF_3V 0 SIM_REF VOLT=3
* U31: SN74LVC2G17DBVR | functional powered logic
XU31_6 Net__R54_Pad2__1d3b4114 0 0 Net__R56_Pad1__8f063ae8 V3V3 0 SIM_GATE_4 HYS=.15
XU31_4 Net__R55_Pad2__f60f7b5e 0 0 HW_GATE_ACTUAL V3V3 0 SIM_GATE_4 HYS=.15
* Bench fault injection across the actual mean capacitor
RFAULT_C128 Net__U61B____466700c2 0 {if(CSHORT,1m,1e15)}
RFAULT_C151 Net__U71B____4103b248 0 {if(CSHORT_B,1m,1e15)}
