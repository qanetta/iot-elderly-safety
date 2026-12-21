"""Kiểm tra import các module trong gateway (không chạy vòng lặp).
Chạy: python tools/test_imports.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_imports() -> bool:
    print("Testing imports...")

    try:
        import config
        print(f"  config: OK (SERIAL_PORT={config.SERIAL_PORT})")
    except Exception as e:
        print(f"  config: FAILED - {e}")
        return False

    try:
        import serial_bridge
        print(f"  serial_bridge: OK")
    except Exception as e:
        print(f"  serial_bridge: FAILED - {e}")
        return False

    try:
        import coreiot_client
        print(f"  coreiot_client: OK")
    except Exception as e:
        print(f"  coreiot_client: FAILED - {e}")
        return False

    try:
        from handlers import room, wearable, camera, kitchen
        print(f"  handlers: OK")
    except Exception as e:
        print(f"  handlers: FAILED - {e}")
        return False

    try:
        import storage
        print(f"  storage: OK")
    except Exception as e:
        print(f"  storage: FAILED - {e}")
        return False

    try:
        from alert import alert_manager
        print(f"  alert API: OK ({type(alert_manager).__name__})")
    except Exception as e:
        print(f"  alert: FAILED - {e}")
        return False

    try:
        import vision
        print(f"  vision: OK")
    except Exception as e:
        print(f"  vision: FAILED - {e}")
        return False

    try:
        from web import run_web, update_device_state
        print("  web API: OK")
    except Exception as e:
        print(f"  web: FAILED - {e}")
        return False

    print("\nAll imports successful!")
    return True


if __name__ == "__main__":
    ok = test_imports()
    sys.exit(0 if ok else 1)