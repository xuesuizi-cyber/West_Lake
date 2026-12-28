"""Asset readiness (no token), and write-scoped manual draft publication."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ops'))
from deploy import RELEASE, SHA, TAG, require, valid_path

REPO = 'repos/xuesuizi-cyber/West_Lake'


def inventory():
    packs = json.loads(Path('assets.json').read_text())
    web = set()
    for name, pack in packs.items():
        tag = pack['tag']
        require(re.fullmatch(r'[a-zA-Z0-9_-]+', name) and re.fullmatch(TAG, tag, re.ASCII), 'Invalid pack name or tag')
        require(pack['file'] == f'west-lake-{name}-{tag}.tar', 'Unexpected asset name')
        require(0 < pack['bytes'] < 2**31 and re.fullmatch(SHA, pack['sha256']), 'Invalid archive metadata')
        require(pack['files'], 'Empty asset pack')
        for path, digest in pack['files'].items():
            require(re.fullmatch(SHA, digest), 'Invalid file digest')
            if path.startswith('public/'):
                require(valid_path(path) and path not in web, 'Invalid or duplicate web path: ' + path)
                web.add(path)
    require(web, 'No web packs')
    return packs.values()


def ready(packs):
    pending = []
    for pack in packs:
        if not any(p.startswith('public/') for p in pack['files']):
            continue
        url = f"{RELEASE}/{pack['tag']}/{pack['file']}"
        status = subprocess.check_output(['curl', '-q', '-sSIL', '--max-time', '60', '--proto', '=https',
                                          '-o', '/dev/null', '-w', '%{http_code}', url], text=True)
        if status == '404':
            pending.append(pack['file'])
        else:
            require(status == '200', f'Asset availability check failed: {url} ({status})')
    if pending:
        message = 'Waiting for publication: ' + ', '.join(pending) + '. Source checks only; build and deployment skipped.'
        print('::warning::' + message)
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
            print(message, file=summary)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print('ready=' + ('false' if pending else 'true'), file=output)


def api(path, *args):
    return json.loads(subprocess.check_output(['gh', 'api', REPO + '/' + path, *args]))


def verify(packs, tag, uploads, exact):
    expected = {pack['file']: pack for pack in packs if pack['tag'] == tag}
    assets = {item['name']: item for item in uploads}
    require(expected and (not exact or assets.keys() == expected.keys()), 'Draft must contain exactly the changed packs')
    for name, pack in expected.items():
        asset = assets.get(name)
        require(asset and asset['state'] == 'uploaded' and asset['size'] == pack['bytes'] and
                asset['digest'] == 'sha256:' + pack['sha256'], 'Missing or mismatched upload: ' + name)
        print('Verified', name)


def publish(packs, tag):
    revision = os.environ['GITHUB_SHA']
    require(re.fullmatch(TAG, tag, re.ASCII), 'Invalid release tag')
    require(api('commits/main')['sha'] == revision, 'Dispatch again from the latest main')
    # A draft can refer to main before a tag exists. Never move or reuse a tag.
    refs = api('git/matching-refs/tags/' + tag)
    require(not any(ref['ref'] == 'refs/tags/' + tag for ref in refs), 'Choose a fresh, uncreated tag')
    releases = api('releases?per_page=100', '--paginate', '--slurp')
    drafts = [r for page in releases for r in page if r['draft'] and r['tag_name'] == tag]
    require(len(drafts) == 1, 'Expected one draft with the supplied tag')
    release = 'releases/' + str(drafts[0]['id'])
    for prior in sorted({p['tag'] for p in packs} - {tag}):
        verify(packs, prior, api('releases/tags/' + prior)['assets'], exact=False)
    verify(packs, tag, api(release)['assets'], exact=True)
    result = api(release, '-X', 'PATCH', '-F', 'draft=false', '-f', 'tag_name=' + tag, '-f', 'target_commitish=' + revision)
    require(not result['draft'] and result['tag_name'] == tag and api('commits/' + tag)['sha'] == revision,
            'Published release does not match requested commit')
    verify(packs, tag, result['assets'], exact=True)
    print('Published', result['html_url'])


if __name__ == '__main__':
    if sys.argv[1:] == ['ready']:
        ready(inventory())
    elif sys.argv[1:] == ['publish']:
        publish(inventory(), os.environ['RELEASE_TAG'])
    else:
        raise SystemExit('Expected ready or publish')
