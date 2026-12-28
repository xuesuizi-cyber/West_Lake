"""Create the small static-site artifact, or transfer it from an isolated job."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ops'))
from deploy import HOSTS, check, checksum, inspect, probes, require, validate


def bundle(output):
    dist = Path('dist')
    inspect(dist)
    probes(dist)
    output.mkdir()
    files, packs, sources = {}, {}, {}
    for pack in json.loads(Path('assets.json').read_text()).values():
        for name, digest in pack['files'].items():
            if name.startswith('public/'):
                path = name.removeprefix('public/')
                require(path not in sources, 'Overlapping packs: ' + name)
                sources[path] = (digest, pack['file'])
                packs[pack['file']] = [pack['tag'], pack['bytes'], pack['sha256']]
    for path in sorted(dist.rglob('*')):
        if not path.is_file():
            continue
        name = str(path.relative_to(dist))
        digest = checksum(path)
        expected, source = sources.pop(name, (digest, ''))
        require(expected == digest, 'Modified pack file: ' + name)
        files[name] = [path.stat().st_size, digest, source]
        if not source and not (output / digest).exists():
            shutil.copyfile(path, output / digest)
    require(not sources, 'Missing web assets in dist')
    validate(files, packs)
    for entry in (dist / 'assets').glob('*.js'):
        subprocess.run(['node', '--check', entry], check=True)
    subprocess.run(['node', '--check', dist / 'sw.js'], check=True)
    manifest = {'revision': os.environ['GITHUB_SHA'], 'files': files, 'packs': packs}
    (output / 'manifest.json').write_text(json.dumps(manifest, separators=(',', ':')))
    print(f'Checked {len(files)} files; {len(packs)} remote packs')


def fresh():
    # Permit docs-only commits that didn't start their own deployment. Reject
    # divergent branches and truncated comparisons rather than guessing.
    ref = os.environ['GITHUB_SHA']
    data = json.loads(subprocess.check_output(['gh', 'api', f'repos/xuesuizi-cyber/West_Lake/compare/{ref}...main']))
    require(data['status'] in ('identical', 'ahead') and len(data['files']) < 300, 'Stale revision')
    for entry in data['files']:
        for key in ('filename', 'previous_filename'):
            if key in entry:
                require(re.fullmatch(r'(?:[^/]+\.md|previews/.+|docs/.+)', entry[key]), 'Newer main deployment exists')


def ssh(directory):
    host = os.environ['WESTLAKE_HOST']
    port = int(os.getenv('WESTLAKE_PORT') or '22')
    pin = os.environ['WESTLAKE_HOST_KEY'].strip()
    require(re.fullmatch('[a-zA-Z0-9.:_-]+', host) and 0 < port < 65536, 'Invalid SSH destination')
    require(re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/=]+', pin), 'Expected pinned Ed25519 host key')
    key = directory / 'identity'
    key.write_text(os.environ.pop('WESTLAKE_KEY').strip() + '\n')
    key.chmod(0o600)
    known = directory / 'known_hosts'
    known.write_text('westlake-production ' + pin + '\n')
    return ['ssh', '-T', '-F', '/dev/null', '-i', str(key), '-p', str(port),
            '-oIdentitiesOnly=yes', '-oBatchMode=yes', '-oStrictHostKeyChecking=yes',
            '-oGlobalKnownHostsFile=/dev/null', '-oHostKeyAlias=westlake-production',
            '-oUserKnownHostsFile=' + str(known), '-oConnectTimeout=20', '-oServerAliveInterval=30',
            'westlake-deploy@' + host, 'westlake-v1']


def transfer(action, artifact):
    request = {'revision': os.environ['GITHUB_SHA']}
    if action == 'deploy':
        request = json.loads((artifact / 'manifest.json').read_text())
        require(request['revision'] == os.environ['GITHUB_SHA'], 'Artifact revision mismatch')
        files = request['files']
        validate(files, request['packs'])
    request.update(action=action, run=int(os.environ['GITHUB_RUN_ID']), attempt=int(os.environ['GITHUB_RUN_ATTEMPT']))
    with tempfile.TemporaryDirectory() as tmp:
        args = ssh(Path(tmp))
        fresh()
        with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={'PATH': os.environ['PATH']}) as proc:
            proc.stdin.write(json.dumps(request, separators=(',', ':')).encode() + b'\n')
            proc.stdin.flush()
            if action == 'deploy':
                uploads = json.loads(proc.stdout.readline())['upload']
                for name in uploads:
                    size, digest, pack = files[name]
                    path = artifact / digest
                    require(not pack and path.stat().st_size == size and checksum(path) == digest, 'Bad artifact file')
                    with path.open('rb') as f:
                        shutil.copyfileobj(f, proc.stdin)
                proc.stdin.flush()
                print(f'Transferred {len(uploads)} changed site files')
            expected = json.loads(proc.stdout.readline())['verify']
            if action == 'deploy':
                for name, digest in expected.items():
                    require(files[name][1] == digest, 'Unexpected deployed hash')
            for host in HOSTS:
                check(host, expected)
                print(host, 'verified')
            fresh()
            proc.stdin.write(b'commit\n')
            proc.stdin.flush()
            response = json.loads(proc.stdout.readline())
            require(proc.wait() == 0, 'Remote deployment failed')
            print('Active release:', response['active'])


if __name__ == '__main__':
    _, action, path = sys.argv
    if action == 'bundle':
        bundle(Path(path))
    elif action in ('deploy', 'rollback'):
        transfer(action, Path(path))
    else:
        raise SystemExit('Expected bundle, deploy or rollback')
