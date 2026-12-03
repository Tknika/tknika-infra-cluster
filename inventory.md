# Inventario de hardware · proxmox-gpu

Última actualización: **2026-12-03**

## Resumen

| Componente | Detalle |
| --- | --- |
| CPU | 2 × AMD EPYC 9365 · 72 núcleos / 144 hilos |
| RAM | 503 GiB |
| GPU | 2 × NVIDIA RTX PRO 6000 Blackwell Server Edition |
| Disco | 2 × 960 GB NVMe (sistema) + 1.92 TB NVMe + 3.84 TB NVMe |
| Red | Intel E810-C 4 × SFP + Intel X710 2 × 10GBASE-T |

## GPU

| PCI | Modelo | IOMMU | Asignada a |
| --- | --- | --- | --- |
| `d3:00.0` | NVIDIA RTX PRO 6000 Blackwell Server Edition | 107 | — |
| `d4:00.0` | NVIDIA RTX PRO 6000 Blackwell Server Edition | 108 | — |

## Discos

| Dispositivo | Modelo | Tamaño | Uso |
| --- | --- | --- | --- |
| `nvme0n1` | Micron MTFDKCC960TGP | 960 GB | Sistema · `rpool` (ZFS espejo) |
| `nvme1n1` | Micron MTFDKCC960TGP | 960 GB | Sistema · `rpool` (ZFS espejo) |
| `nvme2n1` | KIOXIA KCD8XPUG1T92 | 1.92 TB | Libre |
| `nvme3n1` | KIOXIA KCD8XPUG3T84 | 3.84 TB | Libre |

## Red

| Tarjeta | Puertos | Uso |
| --- | --- | --- |
| Intel E810-C (SFP) | 4 | — |
| Intel X710 (10GBASE-T) | 2 | — |

En Proxmox aparecen como `nic0`–`nic6`. Solo `nic1` está en uso, como puerto de `vmbr0` (`192.168.220.102/24`).

## Cambios

| Fecha | Cambio |
| --- | --- |
| 2026-12-03 | Inventario inicial |
