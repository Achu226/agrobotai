from src import lan_beacon


def test_beacon_round_trip_and_rejects_other_datagrams():
    assert lan_beacon.parse(lan_beacon.payload(8000)) == 8000
    assert lan_beacon.parse(b'{"service": "other", "port": 8000}') is None
    assert (
        lan_beacon.parse(b'{"service": "AGROBOTAI inference server", "port": 0}')
        is None
    )
    assert lan_beacon.parse(b"\xff\xfe") is None


def test_beacon_only_starts_when_switched_on(monkeypatch):
    monkeypatch.delenv("AGROBOT_BEACON", raising=False)
    assert lan_beacon.start() is False
