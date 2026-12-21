"""Handler cho Camera-C01. Telemetry: cam_fall, cam_lying_sec."""


def handle_camera_packet(packet: dict) -> dict:
    """Chuyển gói tin từ Bridge thành telemetry cho Camera-C01."""
    return {
        "cam_fall": packet.get("cam_fall", False),
        "cam_lying_sec": packet.get("cam_lying_sec", 0),
    }