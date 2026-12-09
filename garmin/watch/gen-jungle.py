"""Regenerates the <iq:products> list in manifest.xml and monkey.jungle (per-size launcher icons).
Run after changing DEVICES. Icons: ../store/make-icon.py."""
import json, os, re, subprocess
DEV = os.path.expanduser("~/.Garmin/ConnectIQ/Devices")
DEVICES = """fr970 fr965 fr955 fr265 fr265s fr165 fr165m fr170 fr170m fr70 fr255 fr255m fr255s fr255sm fr57042mm fr57047mm
fenix7 fenix7pro fenix7pronowifi fenix7s fenix7spro fenix7x fenix7xpro fenix7xpronowifi
fenix843mm fenix847mm fenix8pro47mm fenix8solar47mm fenix8solar51mm
fenix943mm fenix947mm fenix9pro43mm fenix9pro47mm fenix9pro51mm fenix9prosolar47mm fenix9prosolar51mm
epix2 epix2pro42mm epix2pro47mm epix2pro51mm venu2 venu2plus venu2s venu3 venu3s venu441mm venu445mm vivoactive5 vivoactive6""".split()
here = os.path.dirname(os.path.abspath(__file__))
sizes = {}
for d in DEVICES:
    sizes[d] = json.load(open(f"{DEV}/{d}/compiler.json"))["launcherIcon"]["width"]
m = open(f"{here}/manifest.xml").read()
prods = "<iq:products>\n" + "".join(f'            <iq:product id="{d}"/>\n' for d in DEVICES) + "        </iq:products>"
m = re.sub(r"<iq:products>.*?</iq:products>", prods, m, flags=re.S)
open(f"{here}/manifest.xml", "w").write(m)
j = "project.manifest = manifest.xml\n"
for n in sorted(set(sizes.values())):
    dd = f"{here}/resources-icon{n}/drawables"; os.makedirs(dd, exist_ok=True)
    open(f"{dd}/drawables.xml", "w").write('<drawables>\n    <bitmap id="LauncherIcon" filename="launcher_icon.png" />\n</drawables>\n')
    subprocess.run(["python3", f"{here}/../store/make-icon.py", f"{dd}/launcher_icon.png", str(n)], check=True)
for d, n in sizes.items():
    j += f"{d}.resourcePath = $({d}.resourcePath);resources-icon{n}\n"
open(f"{here}/monkey.jungle", "w").write(j)
