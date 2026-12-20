# ESP32-C6 USB Thread radio for Home Assistant

The board runs an OpenThread radio co-processor (RCP). Home Assistant's
OpenThread Border Router (OTBR) runs the Thread stack and routes packets
between Thread and the LAN. Keep the board attached to the OTBR host.
No Wi-Fi credentials are needed on the C6.

## Home Assistant OS

1. If joining an existing Apple or Google Thread network, do this **before
   starting OTBR**. In the Companion app on a phone that already knows the
   network, open **Settings → Connectivity → Thread → Send credentials to
   Home Assistant**, refresh, then choose **Make preferred network**. If
   Thread is missing, add the Thread integration under Devices & services.
2. Connect the same **native USB** socket used for flashing (USB Serial/JTAG,
   not the USB-to-UART bridge) with a data cable. A short USB extension can
   help keep the antenna away from USB 3 interference. For a VM, pass the
   USB device through to the guest. Keep IPv6 enabled on the LAN and HA host.
3. Under **Settings → Apps** (formerly Add-ons), install **OpenThread Border
   Router**. On its **Configuration** tab select the Espressif adapter.
   The tty number can change. Prefer the persistent by-id path if offered.
   Replace the example device path with the one shown on your host:

   ```yaml
   device: /dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_<SERIAL>-if00
   baudrate: "460800"
   flow_control: false
   ```

   USB ignores the nominal baud rate. Leave network device blank and other
   options at defaults. Save, enable start on boot, start, and check the log
   for repeated Spinel timeouts. Only one service can own this serial port.
4. The OTBR integration should appear automatically. Check **Settings →
   Connectivity → Thread** (older versions: **Devices & services → Thread →
   Configure**). Confirm the router is on the preferred network. A first
   network normally appears as `ha-thread-xxxx`.
5. To commission Matter-over-Thread devices, set up the Matter integration.
   For a new network, use the Companion app to share credentials with your
   phone: Android **Settings → Companion app → Troubleshooting → Sync Thread
   credentials**; iPhone **Settings → Connectivity → Thread → Send credentials
   to phone** as administrator. Use the phone on the same LAN with Bluetooth
   enabled to add a Matter device and scan its QR code.

Home Assistant Container has no app store. Run OTBR separately with access
to the USB device and IPv6 networking. Use the radio URL
`spinel+hdlc+uart:///dev/ttyACM0?uart-baudrate=460800` (adjust for the
path inside OTBR), then add the OpenThread Border Router integration using
the reachable OTBR REST URL, typically `http://HOST:8081`. Keep it private.

[HA Thread setup](https://www.home-assistant.io/integrations/thread/) ·
[OTBR integration](https://www.home-assistant.io/integrations/otbr/) ·
[Matter](https://www.home-assistant.io/integrations/matter/)

## Firmware builds and recovery

GitHub Actions builds the firmware on pushes to `main` and on pull requests.
You can also run **Build ESP32-C6 firmware** manually from the **Actions** tab.
Download the `esp32c6-usb-rcp` artifact from a successful run. It contains the
merged flash image and its SHA-256 checksum. After extracting it, run
`sha256sum -c esp32c6-usb-rcp.sha256` from the extracted directory.

### Build locally

Based on Espressif's ESP-IDF v6.1.1 `examples/openthread/ot_rcp` (CC0),
with native USB, 16 MiB flash, and explicit component dependencies in
place of optional debug/coexistence example dependencies. Use this build
only with matching C6 hardware. Install ESP-IDF with ESP32-C6 support.
`idf.sh` defaults to `~/esp/esp-idf` and `~/esp/tools`; set `IDF_PATH` and
`IDF_TOOLS_PATH` if your installation differs. From the project root:

```bash
bash idf.sh build
bash idf.sh merge-bin -o "$PWD/esp32c6-usb-rcp.bin"
```

### Flash and recover

Set up the ESP-IDF environment and identify the board's serial port:

```bash
export IDF_TOOLS_PATH="${IDF_TOOLS_PATH:-$HOME/esp/tools}"
source "${IDF_PATH:-$HOME/esp/esp-idf}/export.sh"
ls -l /dev/serial/by-id/
# Replace this example with your board's path.
PORT='/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_<SERIAL>-if00'
```

Before the first flash, save the original firmware. Skip this step if
you already have a backup. The commands refuse to overwrite an existing
backup directory:

```bash
mkdir -m 700 backup &&
  esptool --chip esp32c6 -p "$PORT" read-flash 0 ALL backup/original.bin &&
  sha256sum backup/original.bin > backup/original.sha256
```

After confirming the backup succeeded:

```bash
# Reflash only if needed. The merged image includes bootloader and
# partition table and clears NVS in the gap before the application.
esptool --chip esp32c6 -p "$PORT" write-flash 0 esp32c6-usb-rcp.bin
# With OTBR stopped, after the board boots:
python check_radio.py "$PORT"
```

Keep `backup/original.bin` private; it is a full flash dump and
could contain credentials. The radio test prints the unique EUI-64;
redact that and USB serial numbers before sharing logs. To replace the RCP
with the previous firmware and data on this same board, use the environment
and PORT above:

```bash
sha256sum -c backup/original.sha256 && esptool --chip esp32c6 -p "$PORT" write-flash 0 backup/original.bin
```
