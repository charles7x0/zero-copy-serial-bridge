# zero-copy-serial-bridge

High-performance bidirectional serial bridge using zero-copy memory forwarding in Python.

---

## Overview

`zero-copy-serial-bridge` is a modular, extensible serial port bridge designed for:

- Low-latency forwarding
- Minimal memory overhead (zero-copy via `memoryview`)
- Clean shutdown lifecycle
- Thread-safe metrics collection
- Production-ready CLI usage

This project demonstrates systems-level thinking, clean architecture, and performance-aware Python design.

---

## Features

- 🔁 Bidirectional serial forwarding
- ⚡ Zero-copy memory forwarding
- 🧵 Thread-safe architecture
- 📊 Built-in metrics tracking
- 🧱 Transport abstraction (extensible beyond serial)
- 🛑 Graceful shutdown handling
- 🖥 CLI-configurable parameters

---

## Architecture

zero-cppy-serial-bridge/
├── main.py
├── cli.py
├── config.py
├── bridge.py
├── transport.py
└── metrics.py


### High-Level Component Diagram
                     +----------------------+
                     |        CLI Layer     |
                     |  (argparse interface)|
                     +----------+-----------+
                                |
                                v
                     +----------------------+
                     |     Config Layer     |
                     |  Immutable dataclass |
                     +----------+-----------+
                                |
                                v
                     +----------------------+
                     |    SerialBridge      |
                     |----------------------|
                     | - lifecycle control  |
                     | - thread management  |
                     | - message buffering  |
                     | - zero-copy forward  |
                     +----+------------+----+
                          |            |
              (Thread L→R)|            |(Thread R→L)
                          v            v
               +--------------+    +--------------+
               |  Transport   |    |  Transport   |
               |   (Left)     |    |   (Right)    |
               +------+-------+    +------+-------+
                      |                   |
                      v                   v
               +-------------+     +-------------+
               | Serial Port |     | Serial Port |
               |   (Real)    |     |  (Virtual)  |
               +-------------+     +-------------+


                     +----------------------+
                     |       Metrics        |
                     |----------------------|
                     | - bytes forwarded    |
                     | - messages           |
                     | - errors             |
                     +----------------------+
                               ^
                               |
                      (thread-safe updates)

### Data Flow (Forwarding Path)

Serial Port (Left)
│
▼
Transport.readinto(buffer)
│
▼
memoryview(buffer[:n]) ← zero-copy
│
▼
Transport.write(...)
│
▼
Serial Port (Right)


### Design Principles

- Separation of concerns
- Dependency injection
- Transport abstraction layer
- Testability via `MockTransport`
- Immutable configuration model

---

## Installation

pip install pyserial

## Usage

python -m serial_bridge \
  --real-port COM5 \
  --virtual-port COM10 \
  --baud 115200

python -m serial_bridge \
  --real-port /dev/ttyUSB0 \
  --virtual-port /dev/ttyV0

python -m src.zero-copy-serial-bridge --real-port COM6 --virtual-port COM7 --baud 115200

## CLI Options

| Option              | Description                     | Default  |
| ------------------- | ------------------------------- | -------- |
| `--real-port`       | Real serial port                | required |
| `--virtual-port`    | Virtual serial port             | required |
| `--baud`            | Baud rate                       | 230400   |
| `--read-size`       | Buffer size                     | 4096     |
| `--idle-sleep`      | Sleep when idle (seconds)       | 0.001    |
| `--message-timeout` | Message flush timeout (seconds) | 0.05     |