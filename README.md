# tartaro-grub

Menú de arranque de **tartaro** (Ubuntu server 26.04 + Windows 11) con el aspecto del splash de
[cyber-romo](https://github.com/MrRomo/cyber-romo): logo de MrRomo, lluvia matrix en amarillo y azul,
y arranque automático con cuenta atrás.

![Menú principal a 1440p](docs/menu-1440.png)

| Opciones avanzadas | 1080p |
|---|---|
| ![Opciones avanzadas](docs/avanzadas-1440.png) | ![Menú a 1080p](docs/menu-1080.png) |

## Instalar

En tartaro, desde la carpeta del repo:

```sh
sudo bash install.sh     # guarda una copia en /var/backups/grub-mrromo; si algo falla, revierte
sudo bash uninstall.sh   # vuelve al menú de Ubuntu
```

No toca la partición EFI, ni el orden de arranque, ni los binarios de GRUB, y no reinicia.
`install.sh` se niega a correr en un equipo que no se llame `tartaro`.

Para reiniciar una sola vez en Windows desde Ubuntu:

```sh
sudo grub-reboot "Windows 11" && sudo reboot
```

## Qué hay

| Ruta | Qué es |
|---|---|
| `09_mrromo` | Va a `/etc/grub.d`. Escribe las tres entradas; las de Linux salen del `10_linux` de Ubuntu, así que los kernels nuevos aparecen solos |
| `99-mrromo.cfg` | Va a `/etc/default/grub.d`. Tiempo de espera, resolución y tema |
| `theme/` | El tema generado, que se copia a `/boot/grub/themes/mrromo` |
| `src/make_theme.py` | Genera `theme/` a partir de `src/assets/` |
| `lab/` | Máquina virtual para probar el menú sin tocar tartaro |

## Cambiar el diseño

El generador corre en un Mac, porque la lluvia usa la fuente Hiragino del sistema:

```sh
python3 -m venv .venv && .venv/bin/pip install -r src/requirements.txt
rm -rf theme && mkdir theme && .venv/bin/python src/make_theme.py theme src/assets
```

Tres límites de GRUB explican casi todo el código:

- **Secure Boot** rechaza fuentes externas. Los textos van dibujados en las imágenes, y los nombres
  de las entradas son parte de su icono. Si cambia un nombre en `09_mrromo`, hay que cambiarlo
  también en `make_theme.py`.
- **GRUB no escala menús** ni dice qué resolución tiene. El tema lleva un juego de piezas para 1440p
  y otro para 1080p, y su posición hace que solo se vea el que toca. En pantallas menores se usa el
  de 1080p.
- **Los porcentajes de un tema son enteros.** Con decimales, GRUB descarta el tema y muestra el menú
  de texto.

## Probar antes de instalar

`lab/run.sh` arranca este menú en una máquina virtual con Secure Boot, usando el shim y el GRUB
firmados de tartaro. Necesita podman (`podman machine start`) y, solo la primera vez, acceso por SSH a
tartaro: copia de allí los ficheros de arranque, sin sudo y sin cambiar nada.

```sh
lab/run.sh          # todo, en un minuto más o menos
lab/run.sh shots    # el menú a 1440p, 1080p y 720p
lab/run.sh boot     # qué arrancan las entradas de Ubuntu y Windows
lab/run.sh undo     # que un fallo o una desinstalación dejen GRUB como estaba
lab/run.sh fetch    # vuelve a copiar los ficheros, tras actualizar GRUB o el kernel en tartaro
```

Las capturas quedan en `lab/out/`. Si GRUB rechaza el tema, el comando termina con error y guarda la
pantalla en `lab/out/failed-*.png`. La VM no tiene los discos de verdad: lo correcto en `boot` es un
*kernel panic* en Ubuntu y el error `0xc000000f` en Windows, porque los dos llegaron a arrancar.

`lab/cache/` guarda binarios de Ubuntu y de Microsoft y no se sube al repo.

## Licencias de terceros

- Orbitrox (Orbitron Black): SIL OFL 1.1, `licenses/Orbitron-OFL.txt`.
- Geist Mono: SIL OFL 1.1, `licenses/GeistMono-OFL.txt`.
- Icono de Ubuntu: [Simple Icons](https://simpleicons.org), CC0. Ubuntu y Windows son marcas de
  Canonical y de Microsoft.
