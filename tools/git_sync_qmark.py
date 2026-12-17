# Windows only. Page files are named with '?' in the repository (as the site serves them), which NTFS cannot store:
# on this PC they live as fullwidth '？' copies that git does not look at (sparse checkout excludes '?' paths and
# .git/info/exclude hides the '？' copies). This stages those copies under their real names so a commit carries them.
#   python tools/git_sync_qmark.py            show what would be staged
#   python tools/git_sync_qmark.py --apply    stage it (then: git add -A, git commit)
import os, subprocess, sys

ROOTS = ('full', 'out')
APPLY = '--apply' in sys.argv


def git(*args, data=None):
    return subprocess.run(('git', '-c', 'core.quotepath=false') + args, input=data, capture_output=True, check=True).stdout


index = {}
for rec in git('ls-files', '-s', '-z', '--', *ROOTS).split(b'\0'):
    if rec:
        meta, path = rec.split(b'\t', 1)
        path = path.decode('utf-8')
        if '?' in path:
            index[path] = meta.split()[1].decode()

disk = {}
for root in ROOTS:
    for d, _, fs in os.walk(root):
        for f in fs:
            if '？' in f or '？' in d:
                p = os.path.join(d, f).replace(os.sep, '/')
                disk[p.replace('？', '?')] = p

paths = sorted(disk)
shas = git('hash-object', '-w', '--no-filters', '--stdin-paths', data='\n'.join(disk[p] for p in paths).encode('utf-8')).decode().split()
assert len(shas) == len(paths)
new = dict(zip(paths, shas))
changed = [p for p in paths if p in index and index[p] != new[p]]
added = [p for p in paths if p not in index]
gone = [p for p in index if p not in new]
print('changed %d, added %d, removed %d (of %d tracked)' % (len(changed), len(added), len(gone), len(index)))
if APPLY:
    info = ''.join('100644 %s\t%s\0' % (new[p], p) for p in changed + added)
    info += ''.join('0 %s\t%s\0' % ('0' * 40, p) for p in gone)
    if info:
        git('update-index', '-z', '--add', '--index-info', data=info.encode('utf-8'))
    keep = ''.join(p + '\0' for p in changed + added)
    if keep:
        git('update-index', '-z', '--skip-worktree', '--stdin', data=keep.encode('utf-8'))
    print('staged')
