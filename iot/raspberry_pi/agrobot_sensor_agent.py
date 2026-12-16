#!/usr/bin/env python3
"""
AGROBOTAI Raspberry Pi sensor agent.

Reads the sensors that are physically connected and sends the readings to the AGROBOTAI laptop
server (POST /api/v1/sensors/readings). It never makes up a value: a sensor that cannot be read
is reported as missing (None) and logged, and nothing is sent when no sensor could be read.

Supported sensors (enable the ones you have in config.json):
  dht22        air temperature (°C) + humidity (%)          GPIO data pin, adafruit-circuitpython-dht
  sht31        air temperature (°C) + humidity (%), better than dht22  I2C, adafruit-circuitpython-sht31d
  mlx90614     leaf temperature (°C), without touching it     I2C, adafruit-circuitpython-mlx90614
  ds18b20      soil temperature probe (°C)                   1-Wire (GPIO4), no extra library
  soil_ads1115 capacitive soil moisture v1.2 via ADS1115 ADC  I2C, adafruit-circuitpython-ads1x15
  rs485_npk    7-in-1 soil sensor (moisture, temp, EC, pH, N, P, K) over RS485/Modbus, minimalmodbus
  leaf_wetness rain/leaf-wetness plate on a second ADS1115 channel (%)
  water_tank   float switch: is there water for the pump?      GPIO, gpiozero
  bh1750       light (lux) over I2C                            adafruit-circuitpython-bh1750
  battery_ina219  solar battery voltage and power over I2C     adafruit-circuitpython-ina219

Optional actions (off by default):
  pump         waters when the soil is dry, through a relay, with hard safety limits (pump_blocked)
  camera       sends a leaf photo to the AI every N minutes in daylight (rpicam-still).
               With self_check on, it switches its own light on and takes a second photo when the AI is unsure,
               and pauses watering when a disease that spreads in water is found on wet leaves
Both can also be started with the "Water now" / "Take photo now" buttons in the app and on the website.

Usage:
  python3 agrobot_sensor_agent.py --test      # read sensors and print, send nothing
  python3 agrobot_sensor_agent.py --test dht22 # read only this sensor, even if it is not enabled yet
  python3 agrobot_sensor_agent.py --once      # read and send one reading
  python3 agrobot_sensor_agent.py             # run forever (every interval_seconds)
  python3 agrobot_sensor_agent.py --find-server
  python3 agrobot_sensor_agent.py --pump-test # run the pump for 3 seconds to check the wiring
  python3 agrobot_sensor_agent.py --light-test # switch the light on for 3 seconds
  python3 agrobot_sensor_agent.py --photo     # send one camera photo now (with the self-check, if enabled)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import glob
import json
import logging
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "config.json"
QUEUE_PATH = HERE / "unsent_readings.jsonl"
PUMP_LOG_PATH = HERE / "pump_runs.json"  # start times, kept on disk so a restart cannot reset the daily limit
PUMP_MAX_SECONDS = 300  # no config value can run the pump longer than this in one go
HOLD_MAX_HOURS = 12  # no server answer can pause watering longer than this
SERVICE_NAME = "AGROBOTAI inference server"
log = logging.getLogger("agrobot-agent")


# ---------------------------------------------------------------- sensors

def read_dht22(cfg: dict) -> dict:
    import adafruit_dht  # pip install adafruit-circuitpython-dht
    import board

    pin = getattr(board, f"D{int(cfg.get('gpio', 17))}")
    dht = adafruit_dht.DHT22(pin, use_pulseio=False)
    try:
        # DHT sensors often fail single reads; retry a few times, never substitute a value
        for _ in range(5):
            try:
                t, h = dht.temperature, dht.humidity
                if t is not None and h is not None:
                    return {"air_temp_c": round(float(t), 1), "humidity_pct": round(float(h), 1)}
            except RuntimeError:
                pass
            time.sleep(2.2)
        raise RuntimeError("DHT22 gave no valid reading after 5 tries (check wiring and the 10k pull-up)")
    finally:
        dht.exit()


def read_sht31(cfg: dict) -> dict:
    import adafruit_sht31d  # pip install adafruit-circuitpython-sht31d
    import board

    sensor = adafruit_sht31d.SHT31D(board.I2C(), address=int(str(cfg.get("i2c_address", "0x44")), 16))
    return {"air_temp_c": round(sensor.temperature, 1), "humidity_pct": round(sensor.relative_humidity, 1)}


def read_mlx90614(cfg: dict) -> dict:
    import adafruit_mlx90614  # pip install adafruit-circuitpython-mlx90614
    import board

    temp = adafruit_mlx90614.MLX90614(board.I2C(), address=int(str(cfg.get("i2c_address", "0x5A")), 16)).object_temperature
    if not -40 <= temp <= 85:  # the chip sets its error bit, which reads as several hundred degrees
        raise RuntimeError(f"MLX90614 gave an impossible leaf temperature ({temp:.0f} °C)")
    return {"leaf_temp_c": round(temp, 1)}


def read_ds18b20(cfg: dict) -> dict:
    devices = glob.glob("/sys/bus/w1/devices/28-*/w1_slave")
    if cfg.get("device_id"):
        devices = [d for d in devices if cfg["device_id"] in d]
    if not devices:
        raise RuntimeError("No DS18B20 found. Enable 1-Wire (sudo raspi-config > Interface Options) and check the 4.7k pull-up.")
    lines = Path(devices[0]).read_text().splitlines()
    if not lines or not lines[0].strip().endswith("YES") or "t=" not in lines[-1]:
        raise RuntimeError("DS18B20 CRC check failed")
    temp = int(lines[-1].split("t=")[1]) / 1000.0
    if temp == 85.0:  # power-on reset value, not a measurement
        raise RuntimeError("DS18B20 returned its 85 °C reset value")
    return {"soil_temp_c": round(temp, 2)}


def read_soil_ads1115(cfg: dict) -> dict:
    import adafruit_ads1x15.ads1115 as ADS  # pip install adafruit-circuitpython-ads1x15
    import board
    import busio
    from adafruit_ads1x15.analog_in import AnalogIn

    ads = ADS.ADS1115(busio.I2C(board.SCL, board.SDA), address=int(str(cfg.get("i2c_address", "0x48")), 16))
    chan = AnalogIn(ads, int(cfg.get("channel", 0)))  # plain number: version 3 of the library removed ADS.P0
    raw = sum(chan.value for _ in range(10)) / 10
    dry, wet = float(cfg["calibration_dry_raw"]), float(cfg["calibration_wet_raw"])
    if dry == wet:
        raise RuntimeError("Calibrate first: calibration_dry_raw and calibration_wet_raw must differ (see README)")
    pct = (dry - raw) / (dry - wet) * 100.0  # capacitive sensors read lower when wetter
    return {"soil_moisture_pct": round(min(100.0, max(0.0, pct)), 1), "soil_moisture_raw": round(raw)}


def read_rs485_npk(cfg: dict) -> dict:
    import minimalmodbus  # pip install minimalmodbus

    inst = minimalmodbus.Instrument(cfg.get("port", "/dev/ttyUSB0"), int(cfg.get("slave_address", 1)))
    inst.serial.baudrate = int(cfg.get("baudrate", 9600))
    inst.serial.timeout = 1.0
    regs = cfg.get("registers") or {}
    out = {}
    for key, spec in regs.items():  # {"soil_ph": {"address": 3, "scale": 0.1, "signed": false}, ...}
        value = inst.read_register(int(spec["address"]), 0, functioncode=3, signed=bool(spec.get("signed", False)))
        out[key] = round(value * float(spec.get("scale", 1)), 2)
    if not out:
        raise RuntimeError("rs485_npk has no registers configured")
    return out


def read_leaf_wetness(cfg: dict) -> dict:
    r = read_soil_ads1115(cfg)  # same ADC and the same dry/wet calibration
    return {"leaf_wetness_pct": r["soil_moisture_pct"], "leaf_wetness_raw": r["soil_moisture_raw"]}


def read_water_tank(cfg: dict) -> dict:
    from gpiozero import Button  # part of Raspberry Pi OS; pip install gpiozero lgpio

    # The switch closes to GND while it floats, so a cut wire reads as "empty" and the pump stays off
    with Button(int(cfg.get("gpio", 22)), pull_up=True) as switch:
        time.sleep(0.05)
        return {"tank_ok": int(switch.is_pressed)}


def read_bh1750(cfg: dict) -> dict:
    import adafruit_bh1750  # pip install adafruit-circuitpython-bh1750
    import board

    sensor = adafruit_bh1750.BH1750(board.I2C(), address=int(str(cfg.get("i2c_address", "0x23")), 16))
    return {"light_lux": round(sensor.lux)}  # the chip tops out near 54,600 lux, so full sun reads as that


def read_battery_ina219(cfg: dict) -> dict:
    import board
    from adafruit_ina219 import INA219  # pip install adafruit-circuitpython-ina219

    ina = INA219(board.I2C(), addr=int(str(cfg.get("i2c_address", "0x40")), 16))
    volts, amps = ina.bus_voltage, ina.current / 1000  # VIN+ on the battery, so a positive current leaves it
    if volts < 1:
        raise RuntimeError("INA219 sees no battery (check VIN+ and VIN-)")
    return {"battery_v": round(volts, 2), "battery_w": round(-volts * amps, 1)}  # + = the sun is charging it


SENSORS = {"dht22": read_dht22, "sht31": read_sht31, "mlx90614": read_mlx90614, "ds18b20": read_ds18b20,
           "soil_ads1115": read_soil_ads1115, "rs485_npk": read_rs485_npk,
           "leaf_wetness": read_leaf_wetness, "water_tank": read_water_tank, "bh1750": read_bh1750,
           "battery_ina219": read_battery_ina219}


def read_all(config: dict) -> tuple[dict, dict]:
    readings, errors = {}, {}
    for name, cfg in (config.get("sensors") or {}).items():
        if not cfg.get("enabled"):
            continue
        try:
            readings.update(SENSORS[name](cfg))
        except Exception as exc:  # noqa: BLE001 - report every failure, never fill in a value
            errors[name] = f"{type(exc).__name__}: {exc}"
            log.warning("sensor %s failed: %s", name, errors[name])
    return readings, errors


# ---------------------------------------------------------------- pump and camera

def pump_runs(now: float) -> list[float]:
    """Pump starts in the last 24 h. An unreadable log raises, so the pump stays off instead of losing count."""
    runs = json.loads(PUMP_LOG_PATH.read_text()) if PUMP_LOG_PATH.exists() else []
    return [t for t in runs if t > now - 86400]


def pump_blocked(readings: dict, cfg: dict, runs: list[float], now: float, tank_required: bool, manual: bool = False,
                 hold_until: float = 0) -> str:
    """Why the pump must stay off, or "" when it may run. Anything unknown means off.
    A person pressing "Water now" decides about the soil; the empty tank and the daily limit still stop the pump."""
    moisture = readings.get("soil_moisture_pct")
    if moisture is None and not manual:
        return "no live soil moisture reading"
    if tank_required and readings.get("tank_ok") != 1:
        return "water tank is empty or its switch cannot be read"
    if not manual and moisture >= float(cfg.get("start_below_pct", 30)):
        return "soil is moist enough"
    # A plant dying of thirst is worse than a leaf disease, so very dry soil ends the pause
    if not manual and now < hold_until and moisture >= float(cfg.get("critical_below_pct", 15)):
        return "paused: a disease that spreads in water was found on wet leaves"
    if len(runs) >= int(cfg.get("max_runs_per_day", 4)):
        return "daily limit reached (check the sensor, pump and pipe if the soil is still dry)"
    if not manual and runs and now - max(runs) < float(cfg.get("min_gap_minutes", 60)) * 60:
        return "waiting for the last watering to soak in"
    return ""


@contextlib.contextmanager
def relay_on(gpio: int, active_high: bool):
    from gpiozero import OutputDevice

    relay = OutputDevice(gpio, active_high=active_high, initial_value=False)
    try:
        relay.on()
        yield
    finally:  # also on Ctrl+C and on systemctl stop (SIGTERM is turned into SystemExit in main)
        relay.off()
        relay.close()


def run_pump(cfg: dict, seconds: float) -> None:
    with relay_on(int(cfg.get("gpio", 27)), bool(cfg.get("active_high", True))):
        time.sleep(min(PUMP_MAX_SECONDS, max(1.0, seconds)))


def light_on(camera: dict):
    return relay_on(int(camera.get("light_gpio", 23)), bool(camera.get("light_active_high", True)))


def water_if_dry(readings: dict, config: dict, now: float | None = None, manual: bool = False) -> str:
    """Runs the pump when the soil is dry (or on request) and every safety check passes. Returns what it did, for the log."""
    cfg, now = config["pump"], time.time() if now is None else now
    runs = pump_runs(now)
    tank = bool(((config.get("sensors") or {}).get("water_tank") or {}).get("enabled"))
    reason = pump_blocked(readings, cfg, runs, now, tank, manual, config.get("watering_hold_until", 0))
    if reason:
        return f"pump off: {reason}"
    # Counted before it starts: a crash or power cut while pumping can never lead to endless watering
    PUMP_LOG_PATH.write_text(json.dumps(runs + [now]))
    seconds = float(cfg.get("run_seconds", 30))
    run_pump(cfg, seconds)
    return f"pump ran for {min(PUMP_MAX_SECONDS, seconds):.0f} s ({'on request' if manual else 'soil was ' + str(readings['soil_moisture_pct']) + '%'})"


def photo_due(cfg: dict, last: datetime | None, now: datetime) -> bool:
    if not int(cfg.get("from_hour", 7)) <= now.hour < int(cfg.get("to_hour", 17)):
        return False  # dark photos are refused by the server anyway
    return last is None or (now - last).total_seconds() >= max(5, float(cfg.get("every_minutes", 120))) * 60


def take_photo() -> bytes:
    out = subprocess.run(["rpicam-still", "-n", "-t", "2000", "--width", "2304", "--height", "1296", "-o", "-"],
                         capture_output=True, timeout=60)
    if out.returncode or not out.stdout.startswith(b"\xff\xd8"):
        raise RuntimeError(f"camera failed: {out.stderr.decode(errors='replace')[-200:]}")
    return out.stdout


def send_photo(base_url: str, token: str, fields: dict, jpeg: bytes) -> dict:
    boundary = uuid.uuid4().hex
    body = "".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items()).encode()
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="field.jpg"\r\n'
             "Content-Type: image/jpeg\r\n\r\n").encode() + jpeg + b"\r\n"
    req = urllib.request.Request(f"{base_url}/api/v1/sensors/photo", data=body + f"--{boundary}--\r\n".encode(),
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "X-Sensor-Token": token}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as res:
        return json.loads(res.read().decode())


def check_plant(base_url: str, token: str, config: dict) -> dict:
    """One photo, and a second one under the Pi's own light when the AI is unsure or the photo was refused.
    The server's answer also says whether watering must pause."""
    camera = config.get("camera") or {}
    fields = {"crop": camera.get("crop", ""), "plot": camera.get("plot", ""), "readings": json.dumps(read_all(config)[0])}
    answer = None
    try:
        answer = send_photo(base_url, token, fields, take_photo())
    except urllib.error.HTTPError as exc:
        if exc.code != 422 or not camera.get("self_check"):
            raise
        log.info("first photo refused (too dark, blurred or no leaf); trying again with the light")
    if camera.get("self_check") and (answer is None or (answer.get("check") or {}).get("next") == "recheck"):
        with light_on(camera):
            second = take_photo()
        again = fields | {"rechecked": "true"} | ({"first_scan_id": answer["scan"]["id"]} if answer else {})
        try:
            answer = send_photo(base_url, token, again, second)
        except urllib.error.HTTPError as exc:
            if answer is None or exc.code != 422:
                raise
            log.info("second photo refused; keeping the first answer")
    check = answer.get("check") or {}
    # shortcut: kept in memory; a restart ends the pause early, which only means one normal watering
    config["watering_hold_until"] = (time.time() + min(HOLD_MAX_HOURS, float(check.get("hold_hours", 0))) * 3600
                                     if check.get("watering") == "hold" else 0)
    return answer


# ---------------------------------------------------------------- server

def _get_json(url: str, timeout: float) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as res:
        return json.loads(res.read().decode())


def is_agrobot(base_url: str) -> bool:
    try:
        return _get_json(f"{base_url}/health", 3).get("service") == SERVICE_NAME
    except Exception:  # noqa: BLE001
        return False


def find_server(port: int = 8000) -> str | None:
    """Scans this Pi's /24 subnet for the AGROBOTAI server (same idea as the phone app)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("10.255.255.255", 1))  # no packet is sent
        own = s.getsockname()[0]
    prefix = own.rsplit(".", 1)[0]

    def probe(host: str) -> str | None:
        try:
            with socket.create_connection((host, port), timeout=0.7):
                pass
        except OSError:
            return None
        url = f"http://{host}:{port}"
        return url if is_agrobot(url) else None

    with concurrent.futures.ThreadPoolExecutor(64) as pool:
        for url in pool.map(probe, [f"{prefix}.{i}" for i in range(1, 255)]):
            if url:
                return url
    return None


def send(base_url: str, token: str, payload: dict) -> None:
    req = urllib.request.Request(f"{base_url}/api/v1/sensors/readings", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "X-Sensor-Token": token}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as res:
        if res.status != 201:
            raise RuntimeError(f"server answered {res.status}")


def fetch_commands(base_url: str, token: str, device_id: str) -> list[str]:
    """Buttons pressed in the app or on the website since the last call: "water", "photo"."""
    req = urllib.request.Request(f"{base_url}/api/v1/sensors/commands?device_id={urllib.parse.quote(device_id)}",
                                 headers={"X-Sensor-Token": token})
    with urllib.request.urlopen(req, timeout=5) as res:
        return json.loads(res.read().decode())["actions"]


def water_on_request(config: dict) -> str:
    if not (config.get("pump") or {}).get("enabled"):
        return "pump off: not enabled in config.json"
    tank_cfg = (config.get("sensors") or {}).get("water_tank") or {}
    readings = read_water_tank(tank_cfg) if tank_cfg.get("enabled") else {}  # fresh: the last reading may be a minute old
    return water_if_dry(readings, config, manual=True)


def send_field_photo(server: str | None, port: int, token: str, config: dict) -> None:
    try:  # shortcut: a photo taken while the server is off is dropped; the next one comes in every_minutes
        server = server or find_server(port)  # a camera-only Pi sends no readings, so nobody looked yet
        if server is None:
            raise RuntimeError("AGROBOTAI server not found on this network")
        answer = check_plant(server, token, config)
        check = answer.get("check") or {}
        log.info("field photo checked: scan %s, %s, watering %s", answer["scan"].get("id"),
                 "asked for an expert" if check.get("ask_expert") else answer["scan"].get("summary_state"), check.get("watering"))
    except urllib.error.HTTPError as exc:
        log.warning("server refused the photo: %s %s", exc.code, exc.read().decode(errors="replace")[:200])
    except Exception as exc:  # noqa: BLE001
        log.warning("field photo failed: %s", exc)


def wait_and_obey(seconds: float, server: str | None, token: str, device_id: str, config: dict, port: int) -> None:
    """Waits for the next reading, asking every 5 s whether a button was pressed. Returns early after acting,
    so the new pump count and readings reach the phone at once."""
    camera = config.get("camera") or {}
    listens = server and ((config.get("pump") or {}).get("enabled") or camera.get("enabled"))
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        time.sleep(min(left, 5) if listens else left)
        if not listens:
            return
        try:
            actions = fetch_commands(server, token, device_id)
        except Exception as exc:  # noqa: BLE001 - server off or too old: the next reading reports it
            log.debug("no commands: %s", exc)
            continue
        if "water" in actions:
            try:
                log.info("asked to water: %s", water_on_request(config))
            except Exception as exc:  # noqa: BLE001
                log.error("pump failed and is off: %s", exc)
        if "photo" in actions and camera.get("enabled"):
            send_field_photo(server, port, token, config)
        if actions:
            return


def flush_queue(base_url: str, token: str) -> None:
    if not QUEUE_PATH.exists():
        return
    pending = [json.loads(line) for line in QUEUE_PATH.read_text().splitlines() if line.strip()]
    remaining = []
    for i, payload in enumerate(pending):
        try:
            send(base_url, token, payload)
        except Exception:  # noqa: BLE001 - keep this and everything after it for the next try
            remaining = pending[i:]
            break
    if remaining:
        QUEUE_PATH.write_text("".join(json.dumps(p) + "\n" for p in remaining))
    else:
        QUEUE_PATH.unlink()
        log.info("sent %d queued readings", len(pending))


def queue(payload: dict, max_lines: int = 5000) -> None:
    lines = QUEUE_PATH.read_text().splitlines() if QUEUE_PATH.exists() else []
    lines = (lines + [json.dumps(payload)])[-max_lines:]
    QUEUE_PATH.write_text("\n".join(lines) + "\n")


# ---------------------------------------------------------------- main loop

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", nargs="?", const="all", choices=["all", *SENSORS], help="read all enabled sensors, or just this one, and print; send nothing")
    ap.add_argument("--once", action="store_true", help="send one reading and exit")
    ap.add_argument("--find-server", action="store_true", help="look for the AGROBOTAI laptop on this Wi-Fi")
    ap.add_argument("--pump-test", action="store_true", help="run the pump for 3 seconds and exit")
    ap.add_argument("--light-test", action="store_true", help="switch the light on for 3 seconds and exit")
    ap.add_argument("--photo", action="store_true", help="send one camera photo and exit")
    args = ap.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # so a running pump is switched off on systemctl stop
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if not CONFIG_PATH.exists():
        print(f"Missing {CONFIG_PATH.name}. Run:  cp config.example.json config.json  and edit it (see README.md).")
        return 2
    config = json.loads(CONFIG_PATH.read_text())
    if args.test and args.test != "all":
        config["sensors"] = {args.test: (config.get("sensors") or {}).get(args.test, {}) | {"enabled": True}}
    port = int(config.get("server_port", 8000))
    if args.find_server:
        url = find_server(port)
        print(url or "No AGROBOTAI server found on this network (is start.bat running? is the laptop's Wi-Fi 'Private'?)")
        return 0 if url else 1

    pump, camera = config.get("pump") or {}, config.get("camera") or {}
    if args.pump_test:
        run_pump(pump, 3)
        print("Pump ran for 3 seconds. If it did not, check the relay wiring, its supply and active_high in config.json.")
        return 0

    if args.light_test:
        with light_on(camera):
            time.sleep(3)
        print("The light was on for 3 seconds. If not, check the relay wiring, its supply and light_active_high in config.json.")
        return 0

    server = None if config.get("server_url", "auto") == "auto" else config["server_url"].rstrip("/")
    token = config.get("sensor_token", "")
    if not args.test and not token:
        log.error("sensor_token is empty. On the laptop run:  python scripts\\sensor_token.py  and copy the token here.")
        return 2

    if args.photo:
        server = server or find_server(port)
        if server is None:
            print("No AGROBOTAI server found on this network")
            return 1
        try:
            answer = check_plant(server, token, config)
            print(json.dumps({"scan": {k: v for k, v in answer["scan"].items() if k != "result"}, "check": answer.get("check")}, indent=2))
        except urllib.error.HTTPError as exc:
            print(f"server refused the photo: {exc.code} {exc.read().decode(errors='replace')[:300]}")
            return 1
        return 0

    device_id = config.get("device_id", socket.gethostname())
    last_photo = None
    while True:
        readings, errors = read_all(config)
        if pump.get("enabled") and readings:
            try:
                readings["pump_runs_24h"] = len(pump_runs(time.time()))
            except (OSError, ValueError) as exc:
                log.error("pump log unreadable, pump stays off: %s", exc)
            readings["watering_hold"] = int(time.time() < config.get("watering_hold_until", 0))
        if camera.get("enabled") and readings:
            readings["camera_on"] = 1  # tells the app to show the "Take photo now" button
        if args.test:
            print(json.dumps({"readings": readings, "errors": errors}, indent=2))
            return 0 if readings else 1
        if readings:
            payload = {"device_id": device_id,
                       "measured_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                       "readings": readings}
            try:
                if server is None or not is_agrobot(server):
                    found = find_server(port) if config.get("server_url", "auto") == "auto" else None
                    server = found or server
                if server is None:
                    raise RuntimeError("AGROBOTAI server not found on this network")
                flush_queue(server, token)
                send(server, token, payload)
                log.info("sent %s to %s", readings, server)
            except urllib.error.HTTPError as exc:
                log.error("server refused the reading: %s %s", exc.code, exc.read().decode(errors="replace")[:200])
                if exc.code in (401, 503):
                    return 2  # wrong token / ingest disabled: retrying will not help
            except Exception as exc:  # noqa: BLE001 - offline: keep the real reading for later
                queue(payload)
                log.warning("server unreachable (%s); reading queued", exc)
        else:
            log.warning("no sensor could be read; nothing sent")
        if args.once:
            return 0 if readings else 1
        if pump.get("enabled"):
            try:
                log.info(water_if_dry(readings, config))
            except Exception as exc:  # noqa: BLE001 - a pump fault must not stop the sensor readings
                log.error("pump failed and is off: %s", exc)
        if camera.get("enabled") and photo_due(camera, last_photo, datetime.now()):
            last_photo = datetime.now()
            send_field_photo(server, port, token, config)
        wait_and_obey(max(5, int(config.get("interval_seconds", 60))), server, token, device_id, config, port)


if __name__ == "__main__":
    sys.exit(main())
