# Almacenamiento · proxmox-gpu

| Pool | Discos | Tipo | Útil | Para qué |
| --- | --- | --- | --- | --- |
| `rpool` | 2 × Micron 960 GB (PCIe Gen4) | espejo | ~858 GiB | Sistema, `local` (ISOs, plantillas, backups) y `local-zfs` (discos de LXC/VM) |
| `data` | KIOXIA 1.92 TB + KIOXIA 3.84 TB (PCIe Gen5 x4, NUMA 1) | **stripe, sin redundancia** | **5.09 TiB** | Discos de LXC/VM y modelos/datasets |

> ⚠️ `data` **no tiene redundancia**: si falla cualquiera de los dos discos se pierde todo el pool. Decisión de 2026-12-03: se prioriza el espacio, y lo que hay ahí se puede volver a generar o descargar. Nada irrecuperable en `data` sin copia en otro sitio.

## Pool `data`

Creado el 2026-12-03:

```bash
nvme format /dev/nvme2n1 --lbaf=1 --force     # sectores de 4 KiB (venían en 512 B)
nvme format /dev/nvme3n1 --lbaf=1 --force
zpool create -o ashift=12 -o autotrim=on \
  -O compression=lz4 -O atime=off -O xattr=sa -O acltype=posixacl -O mountpoint=/data \
  data /dev/disk/by-id/nvme-KIOXIA_KCD8XPUG1T92_2G70A0A00V23 /dev/disk/by-id/nvme-KIOXIA_KCD8XPUG3T84_4GH0A0530V33
zfs create data/guests
zfs create -o recordsize=1M data/models
pvesm add zfspool data --pool data/guests --content images,rootdir --sparse 1
```

| Dataset | Montaje | Ajustes | Uso |
| --- | --- | --- | --- |
| `data/guests` | `/data/guests` | por defecto | Storage de Proxmox **`data`** (images, rootdir, thin). Para elegirlo al crear un LXC/VM |
| `data/models` | `/data/models` | `recordsize=1M` | Modelos y datasets. Se monta en los LXC con *bind mount* (ver abajo) |

Las GPUs y estos discos están en el mismo NUMA (1).

### Velocidad (fio, 2026-12-03)

| Prueba | Resultado |
| --- | --- |
| Escritura secuencial 1M, 4 jobs, datos incompresibles | ~4.9 GB/s |
| Lectura secuencial 1M, 4 jobs, sin caché ARC (`primarycache=metadata` durante la prueba) | ~12.2 GB/s |

Ejemplo: un modelo de 140 GB (70B en BF16) se lee en ~12 s.

## Montar `/data/models` en un LXC

```bash
pct set <vmid> --mp0 /data/models,mp=/models          # lectura y escritura
pct set <vmid> --mp0 /data/models,mp=/models,ro=1     # solo lectura (para compartir entre varios LXC)
```

Los LXC sin privilegios ven a root del host como `nobody`. Para que root de un LXC pueda escribir, el directorio tiene que ser de `100000:100000` en el host (root del LXC desplazado):

```bash
chown 100000:100000 /data/models
```
