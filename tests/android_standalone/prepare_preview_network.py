"""Generate isolated CI-only pins for an offline APK, never production TLS."""
import base64
import hashlib
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


def require(condition, message):
    if not condition:
        raise SystemExit(message)


HOSTS = {'api.hsaai.invalid', 'auth.hsaai.invalid'}
LOCAL = {'localhost', '10.0.2.2', '127.0.0.1'}
require(os.environ.get('CI') == 'true' and os.environ.get('HSAAI_OFFLINE_PREVIEW') == '1', 'Only for CI offline preview')
require(os.environ.get('EXPO_PUBLIC_API_URL') == 'https://api.hsaai.invalid', 'Unexpected API origin')
require(os.environ.get('EXPO_PUBLIC_KEYCLOAK_ISSUER') == 'https://auth.hsaai.invalid/realms/hsaai', 'Unexpected auth issuer')
xml = Path('mobile/android/app/src/main/res/xml/network_security_config.xml')
client = Path('mobile/src/api/client.ts')
root = ET.parse(xml).getroot()
text = client.read_text(encoding='utf-8')
require(root.tag == 'network-security-config', 'Unexpected network XML')
require(root.find('base-config') is not None and root.find('base-config').get('cleartextTrafficPermitted') == 'false', 'Require HTTPS default')
require(not root.findall('debug-overrides'), 'Unexpected debug trust override')
require(all(c.get('src') == 'system' and c.get('overridePins', 'false') == 'false' for c in root.iter('certificates')), 'Unexpected trust anchor')
seen, generated = set(), set()
for cfg in list(root.findall('domain-config')):
    domains = {d.text.strip() for d in cfg.findall('domain')}
    if domains == LOCAL:
        root.remove(cfg)
        continue
    require(len(domains) == 1 and domains <= HOSTS and not domains & seen, f'Unexpected domain config: {domains}')
    host = next(iter(domains))
    seen.add(host)
    cfg.set('cleartextTrafficPermitted', 'false')
    pinset = cfg.find('pin-set')
    require(pinset is not None, 'Missing pin-set')
    pins = pinset.findall('pin')
    require(len(pins) == 2 and all(p.get('digest') == 'SHA-256' for p in pins), 'Expected primary and backup pins')
    pinset.attrib.pop('expiration', None)  # preview pins must never expire into bypass
    for pin in pins:
        old = 'sha256/' + pin.text.strip()
        require(text.count(old) == 1, f'XML/TypeScript pin drift for {host}')
        key = subprocess.check_output(['openssl', 'genpkey', '-algorithm', 'EC', '-pkeyopt', 'ec_paramgen_curve:prime256v1'])
        spki = subprocess.check_output(['openssl', 'pkey', '-pubout', '-outform', 'DER'], input=key)
        del key  # private test key is never saved or shipped
        new = base64.b64encode(hashlib.sha256(spki).digest()).decode('ascii')
        require(new not in generated and len(base64.b64decode(new, validate=True)) == 32, 'Invalid fixture pin')
        generated.add(new)
        pin.text = new
        text = text.replace(old, 'sha256/' + new, 1)
require(seen == HOSTS and len(generated) == 4, 'Expected two reserved hosts and four unique pins')
require(not any(e.get('cleartextTrafficPermitted') == 'true' for e in root.iter()), 'Cleartext exception remains')
require(len(root.findall('.//pin')) == 4, 'Unexpected pin count')
require(set(re.findall(r"sha256/([A-Za-z0-9+/=]+)", text)) == generated, 'TypeScript contains mismatched pins')
# Write only after all checks pass. These two files are changed in the disposable runner.
ET.indent(root)
ET.ElementTree(root).write(xml, encoding='utf-8', xml_declaration=True)
client.write_text(text, encoding='utf-8')
print('PASS: four matching SPKI fixture pins; no cleartext exceptions; reserved offline hosts only')
