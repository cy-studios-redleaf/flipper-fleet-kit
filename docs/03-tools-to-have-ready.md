# 03 — Tools to have ready

What to install and pack **before** something breaks. Check it in one go:

```bash
.venv/bin/python collectors/check_ready.py
```

It reports the firmware, battery, SD card space and missing apps. It only reads.

## Already on every Flipper

| Tool | Use it for |
| --- | --- |
| GPIO → USB-UART Bridge | Open a stuck machine's console from your laptop. See [the rescue console](04-rescue-console.md) |
| Infrared → Universal Remotes | Turn a lab screen or TV on and off when its remote is missing |
| Sub-GHz → Read | See whether your own door or gate remote transmits at all |
| NFC, RFID, iButton → Read | Check that your own tag still works |

## Install these first (free)

They are in the official app catalogue. Use the Flipper mobile app, or [lab.flipper.net](https://lab.flipper.net/apps) in a browser.

| App | Why |
| --- | --- |
| **UART Terminal** | Read a machine's console on the Flipper itself, with no laptop |
| **UART Logger** | Record start-up messages to the SD card, so you can read them later |
| **Wire Tester** | Beeps when a wire is unbroken. Test your jumpers before you blame the machine |

## Add these if they fit your setup

| App | Why | Also needs |
| --- | --- | --- |
| **LAN Tester** | Tests a wall socket: link, address, gateway, VLAN. Good when no laptop is free | A W5500 Ethernet board |
| **Weather Station** | Reads your own radio thermometers. The built-in Sub-GHz app does not decode most of them | Nothing |
| **Temp sensors reader** | Temperature of a cabinet or a crawl space | A wired sensor |
| **i2c Tools** | Finds small sensor boards on a bench | Nothing |
| **SPI Mem Manager** | Saves a copy of a BIOS chip before a repair | A chip clip. **Check the chip's voltage first:** many laptop chips use 1.8 V, and the Flipper's 3.3 V can destroy them |

LAN Tester can also scan ports and capture traffic. Use it on your own network only.

## Pack these

- Flipper, charged, with an SD card
- A USB-C cable that **carries data**. Many charge only
- Jumper wires, and one three-wire lead labelled GND, TX and RX
- For the network: a spare Ethernet cable and the [RJ45 client link](https://github.com/cy-studios-redleaf/rj45-client-link) guide

## Left out on purpose

- **Wi-Fi deauthentication, beacon spam and fake login pages.** They disrupt other people.
- **Tag cloning and code fuzzing.** Not needed to look after your own machines.
- **BadUSB scripts.** Typing commands into a computer unattended is easy to get wrong, and the console does the same job where you can see it.

## Not tested yet

The scripts are tested against a pretend Flipper built from the official firmware source (release 1.5.1). The apps above were chosen from their catalogue descriptions and have not been tried for this kit. If you try one, please say how it went in Issues.
