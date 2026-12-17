# Windows only: writes the repository's '?'-named files to disk as fullwidth '？' copies (see git_sync_qmark.py).
#   python tools/git_checkout_qmark.py out            restore every '?' file under out/ from HEAD
#   python tools/git_checkout_qmark.py full --missing  only the ones not on disk yet
import os, subprocess, sys

root, only_missing = sys.argv[1], '--missing' in sys.argv
out = subprocess.run(['git', '-c', 'core.quotepath=false', 'ls-tree', '-r', '-z', 'HEAD', '--', root], capture_output=True, check=True).stdout
todo = []
for rec in out.split(b'\0'):
    if rec:
        meta, path = rec.split(b'\t', 1)
        path = path.decode('utf-8')
        if '?' in path:
            dst = path.replace('?', '？')
            if not (only_missing and os.path.exists(dst)):
                todo.append((meta.split()[2].decode(), dst))
p = subprocess.Popen(['git', 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
for sha, dst in todo:
    p.stdin.write(sha.encode() + b'\n'); p.stdin.flush()
    size = int(p.stdout.readline().split()[2])
    data = p.stdout.read(size); p.stdout.read(1)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(data)
p.stdin.close()
print('written', len(todo))
