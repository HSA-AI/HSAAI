"""Check the APK contains an embedded JS bundle and only the requested ABI."""
import sys
from zipfile import ZipFile

apk, abi = sys.argv[1:]
with ZipFile(apk) as z:
    names = z.namelist()
    bundle = "assets/index.android.bundle"
    assert bundle in names and z.getinfo(bundle).file_size > 10000, "Embedded JS bundle absent or empty"
    abis = {n.split("/")[1] for n in names if n.startswith("lib/") and n.endswith(".so")}
    assert abis == {abi}, f"Unexpected native ABIs: {abis}"
    assert any(n.startswith(f"lib/{abi}/") and "hermes" in n and n.endswith(".so") for n in names), "Hermes missing"
    assert z.testzip() is None, "Corrupt APK entry"
print(f"PASS: embedded JS bundle, native ABI={abi}, Hermes and ZIP CRC")
