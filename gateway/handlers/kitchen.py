"""Handler cho Kitchen-K01."""


def handle_kitchen_packet(packet: dict) -> dict:
    return {
        "gas_raw": packet.get("gas_raw", 0),
        "stove_temp": packet.get("stove_temp", 0),
        "valve": packet.get("valve", 0),
    }