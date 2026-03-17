# sync_zero_copy_bridge.py
import serial
import threading
import time
import sys
import logging
from colorama import init as colorama_init, Fore, Style

# ========== USER SETTINGS ==========
REAL_PORT = "COM5"
VIRTUAL_PORT = "COM10"
BAUD = 230400

READ_SIZE = 4096         # read buffer size
CPU_SLEEP = 0.001       # sleep when no data (5 ms)
LOG_TO_FILE = False
LOG_FILE = "serial_bridge.log"
LOG_HEX = False          # True to show hex bytes
HIGH_WATER_MARK = 65536  # bytes in buffer considered suspicious (heuristic)
# ===================================

colorama_init()  # Windows support

# configure logger
logger = logging.getLogger("serial_bridge")
logger.setLevel(logging.DEBUG)
fmt = logging.Formatter("%(asctime)s.%(msecs)03d %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")
sh = logging.StreamHandler(sys.stdout)
sh.setFormatter(fmt)
logger.addHandler(sh)
if LOG_TO_FILE:
    fh = logging.FileHandler(LOG_FILE)
    fh.setFormatter(fmt)
    logger.addHandler(fh)

running = True

def color_wrap(direction, text, level="info"):
    color = Fore.CYAN if "->" in direction else Fore.MAGENTA
    if level == "warn":
        color = Fore.YELLOW
    if level == "error":
        color = Fore.RED
    return f"{color}{direction}{Style.RESET_ALL} {text}"

def log(direction, data, level="info"):
    ts = time.time()
    ts_s = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
    ms = int((ts - int(ts)) * 1000)
    if LOG_HEX:
        payload = data.hex(" ")
    else:
        # try to decode printably, fallback to repr
        try:
            payload = data.decode("utf-8", errors="backslashreplace").encode("unicode_escape").decode()
        except Exception:
            payload = repr(data)
    line = f"[{ts_s}.{ms:03d}] {payload!s}"
    if level == "info":
        logger.info(color_wrap(direction, line))
    elif level == "warn":
        logger.warning(color_wrap(direction, line, level="warn"))
    else:
        logger.error(color_wrap(direction, line, level="error"))

def detect_overrun(ser, before_waiting, read_count):
    """
    Heuristic detection:
      - if before_waiting > 0 and read_count < before_waiting -> possible data loss
      - if before_waiting > HIGH_WATER_MARK -> input buffer piling up (reader may be slow)
    """
    if before_waiting and read_count < before_waiting:
        return "Possible data loss: in_waiting={} read={}".format(before_waiting, read_count)
    if before_waiting and before_waiting > HIGH_WATER_MARK:
        return "High input queue: in_waiting={} > {}".format(before_waiting, HIGH_WATER_MARK)
    return None

def forward(src: serial.Serial, dst: serial.Serial, direction: str, timeout=0.05):
    """
    Forward data byte-by-byte with zero-copy write.
    Messages are logged after 'timeout' seconds of no new bytes.
    """
    global running
    buf = bytearray(READ_SIZE)
    message = bytearray()
    last_time = time.time()

    while running:
        try:
            n = src.readinto(buf)
            now = time.time()
            if n:
                mv = memoryview(buf)[:n]
                dst.write(mv)
                message.extend(mv)
                last_time = now  # reset timeout timer on new data
            else:
                # No data read: check if message timeout expired
                if message and (now - last_time >= timeout):
                    log(direction, message)
                    message.clear()
                    last_time = now
                time.sleep(CPU_SLEEP)

        except serial.SerialException as e:
            log(direction, f"SerialException: {e}".encode("utf-8"), level="error")
            time.sleep(0.1)
        except Exception as e:
            log(direction, f"Exception: {e}".encode("utf-8"), level="error")
            time.sleep(0.1)


def open_ports():
    try:
        ser_real = serial.Serial(REAL_PORT, BAUD, timeout=0)
        ser_virt = serial.Serial(VIRTUAL_PORT, BAUD, timeout=0)
        # set buffers/timeout if needed
        return ser_real, ser_virt
    except Exception as e:
        logger.error("Failed to open ports: %s", e)
        raise

def main():
    global running
    try:
        s_real, s_virt = open_ports()
    except Exception:
        return

    logger.info(f"Bridge running: {REAL_PORT} <-> {VIRTUAL_PORT} at {BAUD}bps")
    t1 = threading.Thread(target=forward, args=(s_real, s_virt, f"{REAL_PORT} -> {VIRTUAL_PORT}"), daemon=True)
    t2 = threading.Thread(target=forward, args=(s_virt, s_real, f"{VIRTUAL_PORT} -> {REAL_PORT}"), daemon=True)
    t1.start()
    t2.start()

    try:
        while True:
            time.sleep(0.2)
    except KeyboardInterrupt:
        logger.info("Stopping bridge (Ctrl+C)...")
        running = False
        time.sleep(0.2)
        try:
            s_real.close()
            s_virt.close()
        except Exception:
            pass
        logger.info("Bridge stopped cleanly.")

if __name__ == "__main__":
    main()