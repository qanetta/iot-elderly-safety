"""Handler cho Room-R01. Telemetry: buzzer, ok_pressed."""


def handle_room_packet(packet: dict) -> dict:
    """Chuyển gói tin từ Bridge thành telemetry cho Room-R01."""
    return {
        "buzzer": packet.get("buzzer", 0),
        "ok_pressed": packet.get("ok_pressed", 0),
    }