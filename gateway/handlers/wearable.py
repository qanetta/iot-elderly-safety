"""Handler cho Wearable-W01. Telemetry: activity, fall, fall_conf (0–1), battery (%), sos."""


def handle_wearable_packet(packet: dict) -> dict:
    """Chuyển gói tin từ Bridge thành telemetry cho Wearable-W01."""
    return {
        "activity": packet.get("activity", "unknown"),
        "fall": packet.get("fall", False),
        "fall_conf": packet.get("fall_conf", 0.0),
        "battery": packet.get("battery", 0),
        "sos": packet.get("sos", False),
    }