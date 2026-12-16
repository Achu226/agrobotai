# AGROBOTAI Raspberry Pi sensor agent

Sends **real** soil and air readings from a Raspberry Pi to the AGROBOTAI laptop server. They appear in the
phone app's **IoT** tab and are passed to the AI advisor. Nothing is simulated: a sensor that can't be read is
reported as missing, and the server refuses physically impossible values (for example moisture above 100%).

## 1. On the laptop

1. Run `start.bat`. It creates the sensor token on first start.
2. Show the token: `.venv\Scripts\python.exe scripts\sensor_token.py`
3. Set the laptop's Wi-Fi to **Private**: Settings → Network & internet → Wi-Fi → your network → *Private network*.
   Otherwise Windows Firewall blocks the Pi. (`start.bat` offers to do this for you.)

## 2. Wiring (Raspberry Pi 3/4/5, physical pin numbers)

| Sensor | Connect | Notes |
|---|---|---|
| **DHT22** (air temp + humidity) | VCC → pin 1 (3.3 V), DATA → pin 11 (GPIO17), GND → pin 9 | A bare sensor needs a 10 kΩ resistor between DATA and 3.3 V; modules already have one |
| **Capacitive soil moisture** (marked 3.3–5 V) | VCC → 3.3 V, GND → GND, AOUT → **ADS1115 A0** | The Pi has no analog input, so the **ADS1115** is required |
| **ADS1115** (ADC) | VDD → pin 17 (3.3 V), GND → pin 14, SCL → pin 5, SDA → pin 3, ADDR → GND | I2C address 0x48 |
| **DS18B20** waterproof probe (soil temp) | Red → pin 1 (3.3 V), Black → pin 6, Yellow → pin 7 (GPIO4) | 4.7 kΩ resistor between Yellow and 3.3 V |
| **RS485 7-in-1 NPK** (optional) | USB-RS485 adapter: A+ → sensor A (yellow), B− → sensor B (blue); sensor brown/black → 12 V supply | Register addresses differ by model; check your sensor's datasheet and edit `registers` in config.json |
| **Leaf-wetness / rain plate** (optional) | VCC → 3.3 V, GND → GND, AO → **ADS1115 A1** | Never power it from 5 V: its output would damage the 3.3 V ADC input. Tilt the plate like a leaf |
| **BH1750** light sensor (optional) | VCC → 3.3 V, GND → GND, SCL → pin 5, SDA → pin 3 | Shares the two I2C wires with the ADS1115. Address 0x23. Reads up to about 54,600 lux, so full sun shows that value. Keep it under a clear cover |
| **SHT31** air temp + humidity (optional, instead of the DHT22) | VCC → 3.3 V, GND → GND, SCL → pin 5, SDA → pin 3 | Address 0x44. Keep it in shade, away from the box's heat. Turn `dht22` off |
| **MLX90614** (GY-906) leaf temperature (optional) | VCC → 3.3 V, GND → GND, SCL → pin 5, SDA → pin 3 | Address 0x5A. It sees a wide cone, so mount it **2–5 cm from one leaf**, or it measures the background |
| **DS3231** clock (optional) | VCC → 3.3 V, GND → GND, SCL → pin 5, SDA → pin 3 | Address 0x68. Keeps the right time without internet. Setup: 4e |
| **White 12 V LED light** (optional) | 12 V + → **second** relay COM, relay NO → light +, light − → supply −; relay IN2 → pin 16 (GPIO23) | Point it at the leaves the camera sees. Same fused 12 V supply as the pump |
| **INA219** solar battery meter (optional) | VCC → 3.3 V, GND → Pi GND, SCL → pin 5, SDA → pin 3, VIN+ → battery +, VIN− → charge controller BAT+ | Measures up to 3.2 A. Put the fuse at the battery + terminal, before VIN+. Address 0x40 |
| **Float switch** in the water tank (optional) | One wire → pin 15 (GPIO22), other → pin 9 (GND) | Must be **closed while it floats**; if it reads the wrong way round, turn the float over |
| **Relay module** for the pump (optional) | IN → pin 13 (GPIO27), GND → GND, VCC as printed on the module | Buy one with a **3.3 V trigger** and set its jumper to **HIGH**. A 5 V low-trigger relay may never switch off from a Pi |
| **Pump** (optional) | Pump supply + → relay COM, relay NO → pump +, pump − → supply − | Separate 12 V supply with a fuse. **Never power the pump from the Pi** |
| **Raspberry Pi Camera** (optional) | Flat cable into the CAMERA port, Pi switched off | Pi 5 needs the narrow 22-pin cable. Check with `rpicam-still -o test.jpg` |

Enable the interfaces: `sudo raspi-config` → *Interface Options* → **I2C** (for the ADS1115) and **1-Wire** (for the DS18B20), then reboot.

## 3. Install on the Pi

```bash
mkdir -p ~/agrobot && cd ~/agrobot
# copy agrobot_sensor_agent.py, config.example.json, requirements.txt, agrobot-sensor.service here
sudo apt install -y python3-venv python3-gpiozero python3-lgpio i2c-tools util-linux-extra
python3 -m venv --system-site-packages venv     # lets the program use gpiozero and lgpio from apt
venv/bin/pip install -r requirements.txt
cp config.example.json config.json     # or config.my_kit.json: the parts bought in December 2026
nano config.json     # paste sensor_token, set enabled true/false for the sensors you wired
```

## 4. Calibrate the soil moisture sensor (once)

1. Hold the sensor in dry air and run `venv/bin/python agrobot_sensor_agent.py --test`. Note `soil_moisture_raw`, then put it in `calibration_dry_raw`.
2. Put the sensor in a glass of water (up to the line), run `--test` again, and put that `soil_moisture_raw` in `calibration_wet_raw`.

Calibrate the leaf-wetness plate the same way: `leaf_wetness_raw` dry → `calibration_dry_raw`, sprayed with water → `calibration_wet_raw`.

## 4b. Automatic watering (optional)

> Use a **12 V DC pump only**. Mains (230 V) pumps can kill: let an electrician wire those.

1. Wire the relay **without water** first and run `venv/bin/python agrobot_sensor_agent.py --pump-test` (3 seconds).
2. Measure how much water `run_seconds` gives, then set `"pump": {"enabled": true, ...}` in config.json.

The pump runs only when the soil is below `start_below_pct`, and stays off when:
- the soil moisture cannot be read, or the float switch (if enabled) says the tank is empty or cannot be read;
- it ran less than `min_gap_minutes` ago, or `max_runs_per_day` times in the last 24 hours (also after a restart).

The **Water now** button (app and website) starts one run within about 10 seconds. It skips the soil and waiting-time
checks, because a person decided, but the empty tank and the daily limit still stop it. Only an administrator or the
`FIELD_CAMERA_USER` account can press it. **Take photo now** works the same way for the camera.

One run never lasts over 300 seconds. It works without the laptop or internet, and it does **not** look at the rain forecast.

## 4c. Automatic field camera (optional)

1. On the server, set `FIELD_CAMERA_USER=<your app username>` in `.env` and restart it.
2. Set `"camera": {"enabled": true, ...}` in config.json, then try one photo: `venv/bin/python agrobot_sensor_agent.py --photo`.

Photos appear in that account's scans. Mount the camera **20–40 cm from a few leaves**: the AI learned from photos of
single leaves, so a wide photo of the whole field gives poor answers.

## 4d. Solar power (optional)

Panel → PWM charge controller → 12 V battery. The controller's LOAD output feeds the pump relay and a 12 V → 5 V 3 A
converter for the Pi.

- Connect the **battery to the controller first**, then the panel, then the load. Disconnect in the opposite order.
- These steps are for a 12 V **lead-acid** battery. Never charge three 3.7 V lithium cells (12.6 V when full) from a lead-acid
  controller (about 14 V): overcharged cells can catch fire. They need a 3S BMS **and** a 12.6 V lithium charger.
- Fuse the battery + wire close to the battery: a shorted 12 V battery can start a fire.
- Set the converter to **5.1 V with a multimeter before** plugging in the Pi. More than 5.25 V can destroy it.
- A 20 W panel and a 7 Ah battery run the Pi for a demo day, **not** day and night: a Pi 4 that runs the AI uses about
  5 W, so 120 Wh a day, while a 20 W panel gives roughly 70 Wh. Nonstop use needs about 50 W and 20 Ah.

## 4e. AI self-check and clock (optional)

Try the light with `--light-test`, then set `"self_check": true` under `camera`. After each automatic photo:

1. If the AI is unsure, or the photo was refused (dark, blurred), the Pi switches its light on and takes a second photo.
   It counts only if it is sure by itself **and** agrees with the first guess. Both scans are kept, with the sensor
   values, so you can compare them for a paper.
2. Still unsure, or the two photos disagree: the app and website tell you to ask an agriculture officer.
3. A disease that spreads in water **and** wet leaves (`leaf_wetness_pct` ≥ 50): automatic watering pauses for 6 hours
   (`FIELD_HOLD_HOURS`). Not when the leaf is 2 °C or more hotter than the air (`LEAF_STRESS_C`), because then the plant is
   thirsty. Soil below `critical_below_pct` and the **Water now** button end the pause.

The sensors decide about watering only; they never change the diagnosis. The limits above are starting values: tune them
on real plants. In full sun the light adds little, so the second photo helps most in shade and in the morning or evening.

**DS3231 clock:** add `dtoverlay=i2c-rtc,ds3231` to `/boot/firmware/config.txt` and reboot. Once, with internet:
`sudo hwclock -w`. Check it with `sudo hwclock -r`.

## 5. Test, then run

```bash
venv/bin/python agrobot_sensor_agent.py --test dht22   # one sensor only, even if it is not enabled yet
venv/bin/python agrobot_sensor_agent.py --test         # prints real readings and errors; sends nothing
venv/bin/python agrobot_sensor_agent.py --find-server  # finds the laptop on the Wi-Fi
venv/bin/python agrobot_sensor_agent.py --once         # sends one reading -> check the app's IoT tab
```

Start it automatically on boot:

```bash
sudo cp agrobot-sensor.service /etc/systemd/system/
sudo systemctl enable --now agrobot-sensor
journalctl -u agrobot-sensor -f     # live log
```

With `"server_url": "auto"`, the agent finds the laptop by itself, even after its IP address changes. If the laptop
is offline, readings are saved in `unsent_readings.jsonl` and sent when it comes back. A device that has sent nothing
for 5 minutes shows as **Disconnected** in the app.
