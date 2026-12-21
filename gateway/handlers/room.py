"""Handler cho Room-R01."""


def handle_room_packet(packet: dict) -> dict:
    """Chuyển gói tin từ Bridge thành telemetry cho Room-R01."""
    return {
        "buzzer": packet.get("buzzer", 0),
        "ok_pressed": packet.get("ok_pressed", 0),
        "temp": packet.get("temp", 0),
        "hum": packet.get("hum", 0),
        "motion": packet.get("motion", 0),
        "door": packet.get("door", 0),
    }