"""Optional Linux desktop launcher. No privileged service."""
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parent
if any(c in str(root) for c in '$`"\\%\n'):raise ValueError('Use a simple folder name')
apps=Path.home()/'.local/share/applications'
apps.mkdir(exist_ok=True,parents=True)
dest=apps/'portable-motion.desktop'
if dest.exists() and 'X-PortableMotion=true' not in dest.read_text():raise ValueError('Application name occupied')
dest.write_text(f"""[Desktop Entry]
Type=Application
Name=Portable Motion
X-PortableMotion=true
Icon=video-x-generic
Terminal=true
Categories=AudioVideo;Video;
Exec=/bin/bash "{root}/launch.sh"
""")
print(dest)
