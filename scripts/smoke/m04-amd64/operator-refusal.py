#!/usr/bin/env python3
"""Authenticated operator Plan refusal; keep cookies and password private."""
import http.cookiejar
from html.parser import HTMLParser
import json
from pathlib import Path
import ssl
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, HTTPSHandler, ProxyHandler, Request
from uuid import uuid4

assert len(sys.argv) == 2
owner = Path('/root/m04-amd64/owner').read_text().strip()
work = Path('/var/tmp/wayfindr-m01-proof/operator')
base = 'https://' + Path('/var/tmp/wayfindr-m01-proof/guest-ip').read_text().strip() + ':8443'
cookies = http.cookiejar.MozillaCookieJar(str(work/'cookies.txt'))
cookies.load(ignore_discard=True, ignore_expires=True)
opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(cookies),
                      HTTPSHandler(context=ssl.create_default_context()))

class Csrf(HTMLParser):
    token = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta' and attrs.get('name') == 'csrf-token':
            self.token = attrs.get('content')

def call(path, data=None, token=None):
    headers={'Accept': 'application/json'}
    if token: headers['X-CSRF-TOKEN']=token
    body=None if data is None else json.dumps(data).encode()
    if body is not None: headers['Content-Type']='application/json'
    request=Request(base+path, data=body, headers=headers)
    try:
        with opener.open(request, timeout=25) as response:
            return response.status, response.read().decode()
    finally:
        cookies.save(ignore_discard=True, ignore_expires=True)

status, html = call('/operator/updates/console')
assert status == 200
parser=Csrf(); parser.feed(html)
assert parser.token
status, raw = call('/operator/updates/reauthenticate',
                   {'current_password': (work/'password.txt').read_text()}, parser.token)
assert status == 200 and json.loads(raw)['reauthenticated'] is True
status, raw = call('/operator/updates')
capabilities=json.loads(raw)
assert status == 200 and capabilities['installation']['ownership'] == owner
assert capabilities['installation']['enrolled'] is False
assert capabilities['managed_execution_available'] is False
assert capabilities['reason'] == 'installation_ineligible'
try:
    call('/operator/updates/plan',
         {'release_tag': 'v1.7.2', 'request_id': str(uuid4())}, parser.token)
except HTTPError as error:
    payload=json.loads(error.read())
    assert error.code == 503 and payload['reason'] == 'installation_ineligible'
    assert payload['installation']['ownership'] == owner
    receipt={'http_status':503,'reason':'installation_ineligible',
             'reported_owner':owner,'managed_execution_available':False,
             'helper_enrolled':False}
else:
    raise AssertionError('ineligible Plan was admitted')
Path(sys.argv[1]).write_text(json.dumps(receipt,sort_keys=True)+'\n')
print('Authenticated M04 Plan refused before helper dispatch.')
