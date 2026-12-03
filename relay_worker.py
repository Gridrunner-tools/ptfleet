#!/usr/bin/env python3
# rfs relay worker - runs on Bob's iPad (iSH). Polls the private job queue on
# gridrunner.tools, executes RFS requests LOCALLY (this network is the one the
# app writes from), posts the raw response back. Stdlib only.
import json, ssl, time, urllib.request, urllib.parse, urllib.error

BASE = 'https://gridrunner.tools/jobs.php'
KEY  = 'k7Rq2mF9tXz4'
ALLOWED = ('unlimitedservice.com', 'pthsg.com')

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def http(url, data=None, timeout=60):
    r = urllib.request.Request(url, data=data, headers={'User-Agent': 'rfs-relay/1'})
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=ctx) as resp:
            return resp.getcode(), resp.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')
    except Exception as e:
        return 0, repr(e)[:400]

def q(extra):
    return BASE + '?' + urllib.parse.urlencode(dict(k=KEY, **extra))

print('rfs relay worker up - polling gridrunner', flush=True)
while True:
    job = None
    try:
        st, b = http(q({'a': 'fetch'}), timeout=45)
        if b.strip() not in ('', 'null'):
            job = json.loads(b)
    except Exception as e:
        print('poll err', repr(e), flush=True)
        time.sleep(10); continue
    if isinstance(job, dict) and job.get('url'):
        host = (urllib.parse.urlparse(job['url']).hostname or '').lower()
        if not any(host == h or host.endswith('.' + h) for h in ALLOWED):
            print('blocked host', host, flush=True); time.sleep(4); continue
        method = (job.get('method') or 'GET').upper()
        url = job['url']; data = None
        if job.get('params'):
            enc = urllib.parse.urlencode(job['params'])
            if method == 'GET':
                url += ('&' if '?' in url else '?') + enc
            else:
                data = enc.encode()
        if job.get('body') is not None:
            data = json.dumps(job['body']).encode()
            if method == 'GET': method = 'POST'
        st2, b2 = http(url, data)
        try:
            http(q({'a': 'result'}), json.dumps({'id': job.get('id'), 'status': st2, 'body': b2[:8000]}).encode())
        except Exception as e:
            print('result post err', repr(e), flush=True)
        print('job', job.get('id'), method, st2, len(b2), flush=True)
    time.sleep(4)
  

