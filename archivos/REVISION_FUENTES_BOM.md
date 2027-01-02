# ECU FSAE - revisión de ingeniería (2027-01-01)
Base: ce3caeebfb881d55f45862a0b704d13c19acba62 (ecu/schematic-pinout, Corr agus dic).
**No fabricar ni utilizar en vehículo sin validación.**

## Cambios
- Dos ACT4533BYH-T independientes (U520 MCU/periféricos, U540 Raspberry Pi, salida J520). Red de referencia Fig. 10 Rev B 5 V / 2.4 A CC típica. Fusibles LV 2 A provisionales. L520/L540 candidato CYA1265-47UH 47 µH (5.5 A nominal, Isat 11 A); footprint pendiente de plano del proveedor. SS54 SMA es alternativa al SK54BL de referencia; validar térmica. Alimentación de Pi por conector provisional, señales UART pendientes y potencia a validar.
- Tres TPS7B6950QDCYRQ1 con ramas LV independientes APPS1, APPS2 y BSE; TLV70033QDDCRQ1 para cada AFE. APPS <20 mA cada uno, BSE 8 mA; LV nominal constante, verificar margen real. Fusible 250 mA provisional; mantener TVS por rama.
- CAN1 y CAN2: dos 5 V independientes TPS7B6950QDCYRQ1, VIO desde MCU_3V3; C578-C581 cerca de los transceptores. R1/R4 120 ohm DNP; poblar solo si es extremo de bus. A 70 mA y LV 14.8 V, disipación LDO ~0.66 W: validar Tj a temperatura ambiente máxima, área de cobre y carga; si no cumple, usar buck. Conectores y protección ESD CAN pendientes.
- LoRa J6.11 pasa de 5 V a 3.3 V (U576 TLV70033QDDCRQ1); verificar pico de TX y consumo del módulo. Nucleo CN11_16 se usa como salida MCU_3V3 para comparadores, clamps y VIO, no se inyecta tensión en ese pin. Mantener JP de alimentación según manual exacto de placa, no conectar USB + fuente externa sin configurar.
- Se reconectan los 6 nets de lectura ADC y FAULT_N a NUCLEO-H7 y protección. Se conservan dos BAT54WS-7-F por canal, uno a MCU_3V3 y otro a GND; son Schottky de clamp, no TVS. Validar corriente de inyección ADC, tensión de clamp, funcionamiento sin MCU energizado y umbrales de comparadores. No reemplazar automáticamente por TVS 3.3 V (tensión de clamp es superior a VRWM).
- MPN y códigos de componentes candidatos añadidos a esquemático; no implica disponibilidad confirmada.

## Estado de validación
KiCad 10.0.8: netlist exportada y verificada para VIN, GND, ramas 5 V/3.3 V y ADC/fallas. ERC **383** (199 errores, 184 advertencias); base: 381 (209 errores y 172 advertencias). Persisten símbolos/footprints de módulos, pines sin conectar, alimentaciones y periféricos pendientes, labels duplicadas locales/globales. El PCB no se modificó. Revisar diseño eléctrico, valores y layout con otro miembro antes de fabricar.

- ACT4533BYH-T JLCPCB C9900013086 sin stock; DigiKey muestra 8000, USD 1.50/unidad al consultar. Solicitar cotización o compra externa/consigna. Datasheet: https://www.mouser.com/datasheet/3/1081/1/ACT4533AB%20Data%20Sheet%20Rev%20B.pdf
- BOM: subtotal parcial según precios publicados, no cotización vinculante; inventario local y SKU/precios pendientes no computados. Confirmar stock/precio, cantidad mínima, basic/extended y tarifa de montaje antes de pedir.
