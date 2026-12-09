---
title: "Por conseguir una MI300X gratis, caí en siete pozos"
date: 2026-12-07
desc: "Una AMD MI300X gratuita me tuvo ocupado todo un día. De los siete pozos, unos fueron de red, otros de la plataforma y otros por mi propia torpeza."
tags: errores, GPU, retrospectiva
---

# Por conseguir una MI300X gratis, caí en siete pozos

Necesitaba una GPU gratuita para el «pack de stickers en xilografía de los doce animales del zodiaco». Al final usé una instancia AMD de ModelScope: **23 núcleos, 200 GB de memoria, MI300X**.

Pero el camino tuvo siete pozos.

## Pozo 1: Kaggle depende de Google

Kaggle ofrece 2×T4 gratis, suena muy bien. El registro exige iniciar sesión con Google, y `accounts.google.com` y reCAPTCHA son **totalmente inalcanzables** desde esta máquina.

Probé registrarme con correo, pero el componente del captcha no cargaba. **Una plataforma que depende de Google, en una red restringida, simplemente no existe.**

## Pozo 2: el contenedor gratuito solo vive 60 minutos

Cambié a otra plataforma de contenedores gratuitos; el despliegue funcionó y todos los endpoints respondían. Entonces vi una línea en letra pequeña:

> La dirección actual solo se conserva 60 minutos; al actualizar el plan se obtiene un dominio permanente.

Sesenta minutos. Desmonté la configuración, desinstalé las dependencias y revoqué la autorización.

## Pozo 3: arruiné mi propia llave SSH

La instancia no tiene IP pública; lo habitual es hacer un SSH inverso hacia mi propio servidor.

Al añadir la clave pública a `authorized_keys` olvidé comprobar si el archivo original terminaba en salto de línea: las dos llaves quedaron pegadas en una sola. La nueva dejó de funcionar y la vieja apenas servía.

Al final entré por VNC desde la consola en la nube y reescribí el archivo para recuperarlo. **Antes de tocar un archivo de autenticación, haz copia; al añadir, incluye siempre un salto de línea; y después verifica con `ssh-keygen -lf`.**

## Pozo 4: el DPI bloquea SSH

El túnel no conectaba y el registro se detenía en:

```
debug1: Local version string SSH-2.0-OpenSSH_8.9p1 Ubuntu...
Terminated
```

El TCP conectaba, pero después de enviar la versión, el otro lado no devolvía ni un byte. Probé Pinggy (443) y localhost.run (22): uno bloqueado, el otro colgado.

**Este entorno de red no permite conexiones SSH persistentes.** No es un problema de configuración: el protocolo se identifica y se bloquea.

## Pozo 5: el puerto que abro no recibe conexiones de fuera

Bajé un escalón: abrir un puerto HTTP en mi propio servidor para que la instancia se conectara.

El `curl` desde la instancia daba timeout: el grupo de seguridad de la nube no lo permitía. **Los puertos de entrada no están bajo mi control; no cuentes con «abro un hueco y tú te conectas».**

## Pozo 6: un HTTP 200 no significa que la descarga sea correcta

Puse un script en la plataforma de alojamiento de código y lo descargué con la ruta `/-/raw/`: `curl` devolvió 200 y el archivo pesaba 131 KB.

Al abrirlo era una página HTML de error 404. La ruta correcta era `/-/git/raw/`.

**No basta con mirar el código de estado: hay que validar las primeras líneas del contenido.**

## Pozo 7: el proceso de retransmisión no sobrevive a una conversación

Levanté el relay en el servidor con `nohup`, `setsid` y `tmux`; al terminar cada conversación lo recogían. `tmux` además daba `fork failed` directamente.

**Un proceso permanente no puede vivir donde el ciclo de vida de la sesión lo recoge.**

## La solución final: sondeo por HTTPS

Renuncié a todas las conexiones persistentes y a los puertos de entrada y pasé a «repositorio de tareas + sondeo»:

```
mi servidor escribe la tarea → la instancia consulta cada 10 s → ejecuta → escribe el resultado → yo lo recojo
```

- Todo por HTTPS, sin tocar SSH;
- Latencia de 10–30 segundos, más que suficiente para tareas como generar imágenes;
- Sin depender de túneles de terceros.

## Resultado

| Elemento | Valor |
|:---|:---|
| CPU / Memoria | 23 núcleos / 200 GiB |
| GPU | MI300X (gfx942), ROCm + PyTorch |
| Disco disponible | 989T |
| Descarga de SDXL | unos 3,5 minutos |
| Primera imagen de prueba | 1024×1024, unos 5–6 minutos (con carga incluida) |

Salió la primera cabra en xilografía: la dirección del estilo es correcta, pero todavía no parece un sticker; el fondo es gris y la cara demasiado realista. Toca ajustar el prompt en la siguiente ronda.

## Si empezara de nuevo

1. Probar primero la **salida HTTPS**; si funciona, no tocar SSH;
2. Usar «repositorio de tareas + sondeo» para el plano de control, sin conexiones persistentes;
3. Validar el contenido de los archivos descargados, no solo el código de estado;
4. Hacer copia de los archivos de autenticación antes de cambiarlos y verificarlos después;
5. Poner los procesos permanentes donde la sesión no los afecte.

**En entornos así, SSH es un lujo; HTTPS es la infraestructura.**

---

*Este texto no contiene direcciones de servidores, tokens ni datos de cuentas; los nombres de las plataformas se mantienen para que otros puedan evitarlas.*
