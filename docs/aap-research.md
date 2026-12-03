# Listening modes over AAP: can Windows open the channel without a driver?

Research notes for the planned Listening Mode control (Off / Noise Cancellation /
Transparency / Adaptive). Nothing here is shipped yet.

## The protocol

AirPods use the Apple Accessory Protocol (AAP) over a **Bluetooth Classic L2CAP
channel on PSM 0x1001**. Community documentation describes the sequence: a
handshake packet, a packet that turns on notifications, and then the listening-mode
packet `04 00 04 00 09 00 0D <mode> 00 00 00` (01 Off, 02 NC, 03 Transparency,
04 Adaptive). The AirPods echo that packet back, and they send it on their own
when the mode is changed with a stem long-press.

Sources (reverse-engineered by the community, not from Apple):
- LibrePods, "AAP Definitions.md" (GPL-3.0 project; we read the doc, not the code)
- tyalie, AAP-Protocol-Definition

## What was tried on Windows 11 (build 26300), as a normal user

| # | Attempt | Result |
|---|---------|--------|
| 1 | WinRT `Windows.Devices.Bluetooth*` namespaces, looking for an L2CAP API | None found. Only RFCOMM (`Rfcomm.RfcommDeviceService`, `StreamSocket`) and GATT are available. |
| 2 | List the Winsock providers (`WSAEnumProtocols`) | Two Bluetooth providers: "MSAFD RfComm [Bluetooth]" and "MSAFD L2CAP [Bluetooth]" (AF_BTH=32, SOCK_STREAM, protocol 0x0100). |
| 3 | `socket(AF_BTH, SOCK_STREAM, BTHPROTO_L2CAP)` | **Works without admin rights.** `SO_PROTOCOL_INFOW` confirms protocol 0x0100. |
| 4 | Same socket with SOCK_SEQPACKET / SOCK_RAW | Rejected (WSAEPROTOTYPE 10044 / WSAEPROTONOSUPPORT 10047). |
| 5 | `connect()` to a dummy address on PSM 0x1001, with the Bluetooth radio off | WSAENETDOWN (10050). RFCOMM fails with exactly the same error, so this test doesn't tell the two apart. |
| 6 | Radio turned **on** (Windows.Devices.Radios, no admin; put back to off afterwards), then `connect()` to a non-existent address | RFCOMM now fails differently, with WSAEADDRNOTAVAIL (10049): it reaches the Bluetooth stack. L2CAP still fails **instantly** with WSAENETDOWN (10050) on every PSM tried (0x1001, 0x0001 SDP, 0x0019). Repeated three times, with the order swapped. |
| 7 | Radio on, `bind()` an L2CAP socket to the local adapter (no remote device at all) | WSAENETDOWN (10050) as well. RFCOMM bind gives 10049. |

## What other sources say

- Microsoft's Winsock Bluetooth documentation names RFCOMM as "the supported
  protocol" and describes `SOCKADDR_BTH.port` only as an RFCOMM channel (1–30). It
  says nothing about L2CAP either way.
- Microsoft's own L2CAP sample (Bluetooth Echo) is a kernel-mode profile driver.
- An OSR developer forum thread says L2CAP connections need a KMDF profile driver.
- A Microsoft patent ("Bluetooth TDI and winsock interface") describes user-mode
  L2CAP sockets through MSAFD/AFD/BTHTDI. That design matches the provider found in
  step 2, but a patent says nothing about how today's stack behaves.
- Another open-source Windows AirPods project reports that Winsock rejects L2CAP
  sockets with WSAESOCKTNOSUPPORT. On this PC, step 3 shows the socket can be
  created, so any rejection would have to come at `connect()`.

## Conclusion so far

**There is no driver-free way.** The "MSAFD L2CAP [Bluetooth]" provider can create a
socket, but with the radio on it still reports "network down" for `bind()` and
`connect()` before sending anything over the air. RFCOMM, on the same radio, gets past
that check. In other words, the user-mode L2CAP provider has no working transport
behind it. A test against the AirPods would fail at the same point, so it wasn't run.

The remaining options all need a kernel driver (unsigned, with Test Mode, or our own
signed one) or admin rights plus WSL2/usbipd.
