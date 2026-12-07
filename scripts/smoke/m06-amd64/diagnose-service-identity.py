#!/usr/bin/env python3
"""Emit fixed M06 role categories when the published observer refuses identity.

The published observer remains authoritative. Private IDs and Docker output
stay inside the disposable guest.
"""

import sys

from service_identity import diagnose


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in {'disk', 'backup'}:
        raise SystemExit(2)
    print('\n'.join(diagnose(sys.argv[1])))
