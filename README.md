# APPS - Sensor de posición del pedal de acelerador

Diseño del circuito del **APPS (Accelerator Pedal Position Sensor)** para el equipo de Fórmula SAE de la UTN.BA. El repositorio reúne la simulación del circuito en LTspice, el proyecto de la placa en Altium Designer, la documentación de los componentes y las imágenes del PCB.

El sistema usa **dos canales redundantes** de lectura del pedal y toma como referencia el reglamento FSAE, en particular los artículos **EV 4.7** y **T 4.2**. Los comparadores (MCP6547) detectan señales fuera de rango, con umbrales de falla en 0,5 V y 4,5 V (T 4.2.10).

## Contenido del repositorio

```
.
├── Altium/        Proyecto de Altium Designer (esquemático y PCB del APPS)
├── LTSpice/       Simulaciones del circuito
├── Footprints/    Footprints, símbolos y modelos 3D de cada componente
├── Datasheets/    Hojas de datos
├── Modelo/        Modelos asociados al proyecto
└── Imagenes/      Capturas del esquemático y renders 3D del PCB
```

## Esquemáticos

### LTspice

Simulaciones del circuito en la carpeta `LTSpice/`:

| Archivo | Descripción |
|---|---|
| `APPS-NormalV4.asc` | Funcionamiento normal de los dos canales, con comparadores para detectar señal fuera de rango |
| `APPS-DesconexionesV2.asc` | Desconexión del sensor y sobretensiones en el canal 1 |
| `APPS-Errores.asc` | Simulacion de posibles errores |

![Circuito](./assets/LTSpice.png)

### Altium Designer

El proyecto `APPS` está en `Altium/APPS/`, con el esquemático y la placa (`APPS.PcbDoc`).

![Esquematico](./assets/Esquematico.png)

## PCB

Vistas en 3D de la placa.

| Frente | Reverso |
|---|---|
| ![PCBFrontal](./assets/PCB_Frontal.png) | ![PCBTrasero](./assets/PCB_Trasero.png) |

## Componentes principales

- **MCP6547 / MCP6546**: comparadores usados para detectar señal fuera de rango.
- **MCP6002**: amplificador operacional doble.
- **SBAT54SLT1G**: diodo Schottky.
- **SMBJ6.5A**: diodo TVS de protección.
- **0467.250NR**: fusible.
- **68001-402HLF / 68001-406HLF**: conectores tipo header.

Los footprints, símbolos y modelos 3D de cada uno están en `Footprints/`, y sus hojas de datos en `Datasheets/`.

## Herramientas

- LTspice (simulación)
- Altium Designer (esquemático y PCB)
- Blender (Modelo 3D pieza auxiliar)

## Cómo usarlo

1. Clonar el repositorio.
2. Para simular, abrir los archivos `.asc` de `LTSpice/` con LTspice.
3. Para ver o editar la placa, abrir el proyecto de `Altium/APPS/` con Altium Designer.