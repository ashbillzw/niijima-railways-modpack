"""Install only the verified one-target wake command. Run once on the host as root."""
import os
import re
import sys
from pathlib import Path


def command(source):
    if not re.fullmatch(rb'wakeonlan (?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\n?', source):
        raise ValueError('Unexpected wake command')
    return source


if __name__ == '__main__':
    import grp
    data = command(Path(sys.argv[1]).read_bytes())
    dest = Path('/usr/local/lib/niijima-wake/wakecomputer.sh')
    with dest.open('xb') as out:
        os.fchown(out.fileno(), 0, grp.getgrnam('www-data').gr_gid)
        os.fchmod(out.fileno(), 0o640)
        out.write(data)
