# 04 — The rescue console

For a machine that is powered on but does not answer on the network. Try [a direct cable](https://github.com/cy-studios-redleaf/rj45-client-link) first. It is faster.

![Three wires: ground to ground, transmit to receive, receive to transmit](three-wires.svg)

## Before you connect anything

- **The machine needs a 3.3 V serial header.** Single-board computers, routers and many small servers have one. **Most laptops do not.**
- **Never connect the Flipper to a round or 9-pin RS-232 port, or to a switch's RJ45 console port.** RS-232 uses higher voltages and can destroy the Flipper. Use a proper console cable there.
- **Connect only the three wires.** Leave the 3.3 V and 5 V pins empty. The machine has its own power.
- If you are not sure of the voltage, measure it, or stop.

## Connect

1. On the Flipper, open **GPIO → USB-UART Bridge**. Set the baud rate to 115200 and the pins to 13, 14.
2. Wire ground first: Flipper pin 11 (GND) to the machine's GND.
3. Flipper pin 13 (TX) to the machine's **RX**.
4. Flipper pin 14 (RX) to the machine's **TX**.
5. Plug the Flipper into your laptop and open the port:

```bash
ls /dev/serial/by-id/                       # find the Flipper
picocom -b 115200 --logfile rescue.log /dev/ttyACM0
```

On Windows, find the COM port in Device Manager and open it in PuTTY as **Serial**, speed 115200.

6. Press Enter. You should see a login prompt. Leave picocom with Ctrl+A, then Ctrl+X.

## Nothing appears?

| You see | Try |
| --- | --- |
| Nothing at all | Swap the TX and RX wires. This is the most common mistake |
| Still nothing | Test each jumper with Wire Tester. Then restart the machine and watch: start-up messages prove the wires are right |
| Start-up messages but no login | The console is not switched on in Linux. See below |
| Random symbols | Wrong speed. Try 9600, 38400, 57600 or 1500000 |
| `Permission denied` | `sudo usermod -aG dialout "$USER"`, then sign out and in |

## Switch the console on before you need it

Do this on each Linux machine that has a header, while it still works. The port name differs: often `ttyS0`, `ttyAMA0` or `ttyS2`.

```bash
sudo systemctl enable --now serial-getty@ttyS0.service
```

To undo it: `sudo systemctl disable --now serial-getty@ttyS0.service`.

Anyone who can reach the header then gets a login prompt, so keep a password on every account.

## First things to type once you are in

These only look:

```bash
ip -br addr                       # does it have an address?
ip route                          # does it know the way out?
systemctl --failed                # did something stop?
df -h /                           # is the disk full?
journalctl -b -p err --no-pager | tail -30
```

`rescue.log` may hold addresses and names. Keep it in `captures/`, which git ignores.
