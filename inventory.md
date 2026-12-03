# Inventario · proxmox-gpu

Datos sacados de la API de Proxmox (MCP `proxmox` y `/api2/json`) el **2026-12-03**.

## Nodo

| Elemento | Valor |
| --- | --- |
| Nombre | `proxmox-gpu` (nodo único, sin clúster) |
| Acceso | `https://proxmox-gpu.tknika.nb:8006` |
| Proxmox VE | 9.3.1 (`pve-manager/9.3.1/4cbab754a7da645d`), sin suscripción |
| Kernel | `7.0.14-30-pve` |
| Arranque | UEFI, Secure Boot desactivado |

## Hardware

| Elemento | Valor |
| --- | --- |
| CPU | 2 × AMD EPYC 9365 (36 núcleos cada uno), 72 núcleos / 144 hilos, 2.4 GHz |
| RAM | 503 GiB |
| GPU | 2 × NVIDIA RTX PRO 6000 Blackwell Server Edition (GB202GL) |
| Gráfica de gestión | ASPEED (BMC) |

### GPUs

| PCI | Modelo | Grupo IOMMU | Uso |
| --- | --- | --- | --- |
| `0000:d3:00.0` | NVIDIA RTX PRO 6000 Blackwell Server Edition | 107 | Libre |
| `0000:d4:00.0` | NVIDIA RTX PRO 6000 Blackwell Server Edition | 108 | Libre |

Cada GPU está en su propio grupo IOMMU, así que se pueden pasar por separado a VMs (PCI passthrough). No hay mdev (vGPU) disponible.

### Discos

| Dispositivo | Modelo | Tamaño | Uso | Salud |
| --- | --- | --- | --- | --- |
| `/dev/nvme0n1` | Micron MTFDKCC960TGP | 960 GB | Sistema (`rpool`) | PASSED, 100 % vida |
| `/dev/nvme1n1` | Micron MTFDKCC960TGP | 960 GB | Sistema (`rpool`) | PASSED, 100 % vida |
| `/dev/nvme2n1` | KIOXIA KCD8XPUG1T92 | 1.92 TB | **Sin usar** | PASSED, 100 % vida |
| `/dev/nvme3n1` | KIOXIA KCD8XPUG3T84 | 3.84 TB | **Sin usar** | PASSED, 100 % vida |

### ZFS

| Pool | Tamaño | Usado | Estado | Discos |
| --- | --- | --- | --- | --- |
| `rpool` | 953 GB | 2.3 GB | ONLINE | `nvme0n1` + `nvme1n1` (por el tamaño, en espejo) |

## Almacenamiento de Proxmox

| ID | Tipo | Contenido | Capacidad | Usado |
| --- | --- | --- | --- | --- |
| `local` | dir (en `rpool`) | backup, iso, vztmpl, import | 858 GiB | ~0 |
| `local-zfs` | zfspool (en `rpool`), thin | images, rootdir | 858 GiB | ~0 |

Ambos comparten el espacio de `rpool`. Los dos KIOXIA todavía no están dados de alta como almacenamiento.

## Red

| Interfaz | Tipo | Estado | Dirección | Notas |
| --- | --- | --- | --- | --- |
| `vmbr0` | bridge | activo | `192.168.220.102/24`, gw `192.168.220.1` | Puerto `nic1`. Único bridge para VMs |
| `nic1` | eth | activo | — | Puerto de `vmbr0` |
| `nic0`, `nic2`–`nic6` | eth | inactivas | — | Sin configurar |

`proxmox-gpu.tknika.nb` resuelve a la IPv6 `fd61:2587:eaf9:cea6:3000:2871:6a58:e5d8`, que no aparece en la configuración de red de Proxmox (probablemente autoconfigurada). La IPv4 `192.168.220.102` no es accesible desde fuera de esa red.

## Cargas

| Tipo | Cantidad |
| --- | --- |
| VMs | 0 |
| Contenedores LXC | 0 |
| ISOs | 0 |
| Plantillas LXC | 0 |
| Backups | 0 |
