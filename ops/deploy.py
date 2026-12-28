#!/usr/bin/python3 -I
"""Root-installed SSH forced command. No shell, checkout or executable uploads."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path('/var/www/westlake')
HOSTS = ('westlake.xuesuizi.top', 'westlake.lovedaria.top')
RELEASE = 'https://github.com/xuesuizi-cyber/West_Lake/releases/download'
TAG = r'v\d+\.\d+\.\d+(?:-[a-zA-Z0-9_.-]+)?'
SHA = r'[a-f0-9]{64}'
BLOCK = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def valid_path(path):
    return len(path) <= 512 and re.fullmatch(r'(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/){0,12}[A-Za-z0-9_-][A-Za-z0-9_.-]{0,254}', path)


def validate(files, packs):
    require(0 < len(files) <= 60000 and len(packs) <= 64, 'Invalid inventory size')
    total = small = archives = 0
    for filename, (tag, size, digest) in packs.items():
        require(re.fullmatch(TAG, tag, re.ASCII) and len(filename) <= 255 and
                re.fullmatch('west-lake-[A-Za-z0-9_-]+-' + re.escape(tag) + r'\.tar', filename), 'Invalid release')
        require(type(size) is int and 0 < size < 2**31 and re.fullmatch(SHA, digest), 'Invalid pack')
        archives += size
    for name, (size, digest, pack) in files.items():
        require(valid_path(name) and re.fullmatch(SHA, digest), 'Invalid file')
        require(type(size) is int and size >= 0 and (pack == '' or pack in packs), 'Invalid source')
        total += size
        if not pack:
            small += size
    require(total <= 12 * 2**30 and archives <= 13 * 2**30 and small <= 128 * BLOCK, 'Site exceeds limits')
    require('index.html' in files and 'sw.js' in files, 'Incomplete site')


def copy_verified(stream, path, size, digest):
    h = hashlib.sha256()
    with path.open('xb') as out:
        while size:
            data = stream.read(min(size, BLOCK))
            require(data, 'Truncated upload')
            size -= len(data)
            h.update(data)
            out.write(data)
        out.flush()
        os.fsync(out.fileno())
    require(h.hexdigest() == digest, 'SHA-256 mismatch: ' + path.name)


def checksum(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(BLOCK), b''):
            h.update(chunk)
    return h.hexdigest()


def restore(stream, needed, stage):
    # assets:pack writes plain ustar. Read regular file data only; never extract
    # headers, links, permissions, extended metadata or paths from the archive.
    while needed:
        member = tarfile.TarInfo.frombuf(stream.read(512), 'utf-8', 'strict')
        require(member.type in (b'0', b'\0') and 0 <= member.size < 2**31, 'Not a regular ustar file')
        name = member.name.removeprefix('public/')
        if member.name.startswith('public/') and name in needed:
            size, digest, _ = needed.pop(name)
            require(size == member.size, 'Wrong member size')
            copy_verified(stream, stage / name, size, digest)
        else:
            stream.seek(member.size, 1)
        stream.seek(-member.size % 512, 1)


def download(pack, meta, needed, stage):
    tag, size, digest = meta
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        archive = Path(tmp) / 'pack'
        with subprocess.Popen(['/usr/bin/curl', '-q', '-fsSL', '--proto', '=https', '--max-time', '900',
                               f'{RELEASE}/{tag}/{pack}'], stdout=subprocess.PIPE) as proc:
            with proc.stdout:
                copy_verified(proc.stdout, archive, size, digest)
                require(not proc.stdout.read(1), 'Oversize pack')
            require(proc.wait() == 0, 'Download failed')
        with archive.open('rb') as f:
            restore(f, needed, stage)


def send(value):
    print(json.dumps(value, separators=(',', ':')), flush=True)


def assemble(stage, sites, files, packs, incoming):
    uploads, missing = {}, {}
    for name, info in files.items():
        size, digest, pack = info
        dest = stage / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        source = next((path for site in sites if (path := site / name).is_file()
                       and path.stat().st_size == size and checksum(path) == digest), None)
        if source:
            os.link(source, dest)
        elif pack:
            missing.setdefault(pack, {})[name] = info
        else:
            uploads[name] = info
    send({'upload': list(uploads)})
    for name, (size, digest, _) in uploads.items():
        copy_verified(incoming, stage / name, size, digest)
    for pack, needed in missing.items():
        download(pack, packs[pack], needed, stage)


def inspect(site):
    require(site.is_dir() and not site.is_symlink(), 'Unsafe release')
    for entry in site.rglob('*'):
        require(not entry.is_symlink() and (entry.is_file() or entry.is_dir()), 'Unsafe release entry')


def hashed(name):
    return valid_path(name) and re.fullmatch(r'(?:assets/.+-[\w-]{8,}|.+/[a-f0-9]{16,64})\.[a-zA-Z0-9]+', name)


def originals(site):
    # Legacy sites have no manifest; take an inventory before adding any
    # fallback links. New deployments retain the complete verified manifest.
    receipt = ROOT / '.native' / site.name
    if receipt.exists():
        return json.loads(receipt.read_text())
    files = {str(p.relative_to(site)): [p.stat().st_size, checksum(p), '']
             for p in site.rglob('*') if p.is_file()}
    save(receipt, files)
    return files


def inherit(stage, sources):
    for prev in sources:
        for name in originals(prev):
            if hashed(name) and not (stage / name).exists():
                (stage / name).parent.mkdir(parents=True, exist_ok=True)
                os.link(prev / name, stage / name)


def prune(keep):
    # Do not let an archived release retain a fourth version via hard links.
    allowed = set()
    for version in keep:
        allowed.update(originals(version))
    for site in keep[1:]:
        for path in site.rglob('*'):
            name = str(path.relative_to(site))
            if name not in allowed and hashed(name) and path.is_file():
                path.unlink()


def probes(site):
    require((site / 'index.html').stat().st_size <= BLOCK, 'Oversize index')
    index = (site / 'index.html').read_text()
    js = re.search(r'<script\b[^>]*\bsrc="/(assets/[^"?]+\.js)"', index)
    require(js and valid_path(js[1]), 'No JS entry point')
    return {name: checksum(site / name) for name in ('index.html', 'sw.js', js[1])}


def check(host, expected, local=False):
    for name, digest in expected.items():
        require(valid_path(name) and re.fullmatch(SHA, digest), 'Invalid probe')
        url = f'https://{host}/' + ('' if name == 'index.html' else name)
        args = ['/usr/bin/curl', '-q', '-fsS', '--max-time', '15', '--noproxy', '*', '-H', 'Cache-Control: no-cache']
        if local:
            args += ['--resolve', f'{host}:443:127.0.0.1']
        with subprocess.Popen([*args, url], stdout=subprocess.PIPE) as proc:
            with proc.stdout:
                actual = hashlib.sha256(proc.stdout.read(32 * BLOCK)).hexdigest()
            require(proc.wait() == 0 and actual == digest, 'Bad response: ' + url)


def sync_dir(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def save(path, data):
    temp = path.with_name('.' + path.name + '.tmp')
    with temp.open('w') as stream:
        json.dump(data, stream, separators=(',', ':'))
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)
    sync_dir(path.parent)


def switch(site):
    current = ROOT / 'current'
    if not site:
        current.unlink(missing_ok=True)
        sync_dir(ROOT)
        return
    link = ROOT / '.next'
    link.unlink(missing_ok=True)
    link.symlink_to(site.relative_to(ROOT))
    link.replace(current)
    sync_dir(ROOT)


def state():
    path = ROOT / '.history'
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    return {'sites': data} if isinstance(data, list) else data


def recover():
    # The atomic .history write is the commit point. The journal survives
    # SIGKILL or reboot at any point, including during cleanup itself.
    journal = ROOT / '.pending'
    if not journal.exists():
        return
    releases = ROOT / 'releases'
    pending = json.loads(journal.read_text())
    before = [releases / name for name in pending['before']]
    after = [releases / name for name in pending['after']['sites']]
    committed = state() == pending['after']
    keep = after if committed else before
    for site in keep:
        require(site.is_dir() and not site.is_symlink(), 'Missing recovery release')
    active = keep[0] if keep else None
    current = ROOT / 'current'
    if not (active and current.is_symlink() and current.resolve() == active):
        switch(active)
    obsolete = [site for site in (before if committed else after) if site not in keep]
    if committed and obsolete:
        prune(keep)
    for site in obsolete:
        if site.exists():
            shutil.rmtree(site)
        (ROOT / '.native' / site.name).unlink(missing_ok=True)
    sync_dir(releases)
    journal.unlink()
    sync_dir(ROOT)


def history(releases):
    current = ROOT / 'current'
    require(current.is_symlink() or not current.exists(), 'current must be a symlink')
    if not current.is_symlink():
        return []
    old = current.resolve(strict=True)
    require(old.parent == releases, 'current outside releases')
    saved = state()
    if saved:
        entries = saved['sites']
        require(entries[0] == old.name, 'current differs from saved state')
        return [releases / name for name in entries]
    # Adopt existing deployments, newest first. Ignore unrelated directories.
    others = [p for p in releases.iterdir() if p != old and not p.name.startswith('.') and (p / 'index.html').is_file()]
    return [old] + sorted(others, key=lambda p: p.stat().st_mtime, reverse=True)


def interrupt(signum, frame):
    raise InterruptedError('Deployment interrupted')


def receive(incoming):
    releases = ROOT / 'releases'
    require(releases.is_dir() and not releases.is_symlink(), 'Invalid releases directory')
    recover()
    sites = history(releases)
    old = sites[0] if sites else None
    for site in sites:
        inspect(site)
    request = json.loads(incoming.readline(16 * BLOCK))
    revision, run, attempt = (request[k] for k in ('revision', 'run', 'attempt'))
    require(re.fullmatch('[0-9a-f]{40}', revision), 'Invalid revision')
    require(all(type(n) is int and 0 < n < 2**63 for n in (run, attempt)), 'Invalid sequence')
    sequence = ROOT / '.sequence'
    rollback = request['action'] == 'rollback'
    # GitHub increments run_attempt but keeps run_id when retrying after a
    # dropped acknowledgement. Never toggle the pointer a second time.
    replay = rollback and state().get('rollback_run') == run
    if sequence.exists():
        prior = json.loads(sequence.read_text())
        require([run, attempt] > prior or (replay and [run, attempt] == prior), 'Stale workflow')
    if rollback:
        require(len(sites) > 1, 'No previous version to restore')
        target = old if replay else sites[1]
        keep = sites if replay else [target, old, *sites[2:3]]
    else:
        require(request['action'] == 'deploy', 'Unsupported action')
        files, packs = request['files'], request['packs']
        validate(files, packs)
        target = releases / f'{revision}-{run}-{attempt}'
        keep = [target, *sites[:2]]
    save(sequence, [run, attempt])
    metadata = ROOT / '.native'
    metadata.mkdir(exist_ok=True)
    after = {'sites': [p.name for p in keep], 'rollback_run': run if rollback else None}
    pending = {'before': [p.name for p in sites], 'after': after}
    try:
        if rollback:
            for name, (size, digest, _) in originals(target).items():
                path = target / name
                require(path.stat().st_size == size and checksum(path) == digest, 'Corrupt rollback target: ' + name)
            if not replay:
                inherit(target, keep[1:])
                save(ROOT / '.pending', pending)
        else:
            # A pre-journal crash must not leave an apparent legacy release.
            with tempfile.TemporaryDirectory(dir=releases, prefix='.stage-') as tmp:
                stage = Path(tmp)
                assemble(stage, sites[:3], files, packs, incoming)
                inherit(stage, keep[1:])
                save(metadata / target.name, files)
                stage.chmod(0o755)
                for directory, _, _ in os.walk(stage, topdown=False):
                    sync_dir(directory)
                save(ROOT / '.pending', pending)
                stage.rename(target)
                sync_dir(releases)
        expected = probes(target)
        signal.alarm(240)
        if not replay:
            switch(target)
        for host in HOSTS:
            check(host, expected, local=True)
        # Require the external runner to see the exact same bytes via both DNS
        # names. EOF, timeout, a failed probe or cancellation reverts the link.
        send({'verify': expected})
        require(incoming.readline(32) == b'commit\n', 'Public checks not confirmed')
        if not replay:
            save(ROOT / '.history', after)
    finally:
        signal.alarm(0)
        recover()
    send({'active': target.name})


if __name__ == '__main__':
    boot = sys.argv[1:] == ['--recover']
    require(boot or os.environ.get('SSH_ORIGINAL_COMMAND') == 'westlake-v1', 'Forced command only')
    os.environ.clear()
    os.umask(0o022)
    for sig in (signal.SIGHUP, signal.SIGTERM, signal.SIGALRM):
        signal.signal(sig, interrupt)
    with (ROOT / '.lock').open('a') as lock:
        signal.alarm(3600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        if boot:
            recover()
        else:
            receive(sys.stdin.buffer)
