import ctypes
import hashlib
import hmac
import json
import os
import sys
from datetime import date
from pathlib import Path

try:
    import winreg
except ImportError:
    winreg = None


PRODUCT_ID = "invoice-folder-tool-v1"
LICENSE_FILENAME = "license.json"
_SIGNING_KEY = bytes.fromhex(
    "e60f49f2bb63a1733ed47d54ba8e35fa"
    "b2045b7b90175076bd44ff7c4fe8db6d"
)


def application_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _windows_machine_guid():
    if winreg is None:
        return ""
    try:
        access = winreg.KEY_READ | getattr(winreg, "KEY_WOW64_64KEY", 0)
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Cryptography",
            0,
            access,
        ) as key:
            return str(winreg.QueryValueEx(key, "MachineGuid")[0])
    except OSError:
        return ""


def _system_drive_serial():
    if os.name != "nt":
        return ""

    root = os.environ.get("SystemDrive", "C:") + "\\"
    volume_serial = ctypes.c_ulong()
    try:
        success = ctypes.windll.kernel32.GetVolumeInformationW(
            ctypes.c_wchar_p(root),
            None,
            0,
            ctypes.byref(volume_serial),
            None,
            None,
            None,
            0,
        )
    except (AttributeError, OSError):
        return ""
    return f"{volume_serial.value:08X}" if success else ""


def machine_code():
    parts = [
        PRODUCT_ID,
        _windows_machine_guid(),
        _system_drive_serial(),
        os.environ.get("COMPUTERNAME", ""),
    ]
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest().upper()
    return "-".join(digest[index : index + 5] for index in range(0, 20, 5))


def _payload_bytes(payload):
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def sign_payload(payload):
    return hmac.new(_SIGNING_KEY, _payload_bytes(payload), hashlib.sha256).hexdigest()


def validate_license(license_path=None):
    path = Path(license_path) if license_path else application_dir() / LICENSE_FILENAME
    if not path.exists():
        return False, f"未找到授权文件：{path}"

    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        payload = document["license"]
        signature = str(document["signature"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return False, f"授权文件格式错误：{exc}"

    expected = sign_payload(payload)
    if not hmac.compare_digest(signature, expected):
        return False, "授权签名无效，文件可能已被修改"

    if payload.get("machine_code") != machine_code():
        return False, "该授权不属于这台电脑"

    expires = str(payload.get("expires", "")).strip()
    if expires:
        try:
            expiry_date = date.fromisoformat(expires)
        except ValueError:
            return False, "授权到期日期格式错误"
        if date.today() > expiry_date:
            return False, f"授权已于 {expires} 到期"

    return True, payload


def _show_error(message):
    full_message = (
        f"{message}\n\n"
        f"本机机器码：{machine_code()}\n\n"
        "请把机器码发给软件提供方获取 license.json，"
        "并将该文件放在程序同一目录。"
    )
    print(full_message)

    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("软件未授权", full_message)
        root.destroy()
    except Exception:
        pass


def require_license():
    valid, result = validate_license()
    if valid:
        return True
    _show_error(result)
    return False
