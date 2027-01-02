# Revisión ECU FSAE — CUATRO FUENTES
Base: 64a7cb5daeaa88e8595e9a3521e41089a5b92516 (Buzzer v2).
El esquemático fue exportado y revisado con KiCad 10.0.8. PCB sin pistas ni contorno; se sincronizaron huellas conocidas y redes, no el layout final.

## Cambios
- U540: R541=30.1k, R543=9.76k, Vout nominal 3.30 V; U520 conserva 5 V. Validar compensación, corriente límite, ESR, arranque, carga y transitorios de ACT4533B.
- LoRa recibe 3V3_GENERAL y conserva C577. MCU_3V3 de Nucleo permanece separado.
- J520: 1=5 V vía F519 de 2 A provisional, 2=GND, 3=TX PB6 CN12_17, 4=RX PB7 CN11_21. Confirmar potencia disponible para Pi, firmware y montaje.
- PCB: Q1 AO3400A SOT-23, J520 1x4, fusibles con nueva huella JFC2410TS según dibujo 2.5x3 mm por pad, 3 mm de separación, ancho total 8 mm. Reserva Pi en Dwgs.User y rule area de huellas en F.Cu, 71x36 mm, provisional; sin Edge.Cuts ni agujeros definitivos.
- Cuatro reguladores externos: U520 U540 U560 U564. CAN1/CAN2/BSE ahora reciben 5 V general con fusible individual; los tres AFE reciben 3V3 general. Eliminar reguladores y protecciones de entrada 12 V en ramas que ya no reciben 12 V requiere revalidar las protecciones de salida y fallas comunes. No equivale a fuentes independientes; requiere aprobación del equipo.

## Pendientes antes de fabricar
- J101 y J102: confirmar conectores físicos y asignar huellas. J501: importar huella exacta Molex 0440670201. L520/L540: importar huella de CYA1265-47UH (C19268672). J6: resolver pads 13/14 a partir de módulo físico, no inventar.
- Confirmar TFT VCC y BL (corriente, polaridad; nunca alimentar LED desnudo sin limitación).
- Revisar selección de fusibles y TVS en todas las salidas, coordinación de protección, tolerancias, corriente máxima y comportamiento al cortocircuito.
- Validar las fuentes y los APPS/BSE con fallas simples, encendido/apagado, referencia ADC, y cumplimiento de la guía. No unir 3V3_GENERAL a salida MCU_3V3 de Nucleo.
- Completar dimensiones Edge.Cuts, montaje Pi, ruteo, DRC y ERC. ERC previo tenía 477 violaciones; esta variante tuvo 437 en el entorno de pruebas, incluyendo bibliotecas estándar no configuradas y errores eléctricos preexistentes. No es un diseño aprobado.
- La BOM es un inventario por referencia; cantidad 1 por referencia, precio/subtotal sin inventar. Revalidar stock y precios y completar los modelos/huellas faltantes antes de comprar.

TFT: VCC y BL siguen pendientes, sin asignar tension por conjetura.
