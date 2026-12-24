"""Portable Markdown snapshots. Only missing files may be imported."""
import io
import re
import zipfile
from pathlib import PurePosixPath
import brain

LIMIT = 16 * 1024 * 1024
GROUPS = (*brain.GROUPS, "Tasks", "Decisions")


def destination(name):
    parts = PurePosixPath(name).parts
    if name == "Home.md":
        target = brain.VAULT / name
    elif len(parts) == 2 and parts[0] in GROUPS and "/".join(parts) == name:
        target = brain.folder(parts[0]) / parts[1]
    else:
        raise ValueError("Unexpected folder")
    if (not name.endswith(".md") or target.name.startswith(".")
            or name == "Conversations/Telegram cursor.md"
            or re.search(r'[\\:*?"<>|\x00-\x1f]', name) or target.is_symlink()):
        raise ValueError("Unsupported file")
    return target


def snapshot():
    buf = io.BytesIO()
    total = 0
    with brain.LOCK, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        paths = [brain.VAULT / "Home.md"]
        for group in GROUPS:
            paths.extend(sorted(brain.folder(group).glob("*.md")))
        for path in paths:
            name = path.relative_to(brain.VAULT).as_posix()
            if name == "Conversations/Telegram cursor.md" or path.name.startswith("."):
                continue
            data = destination(name).read_bytes()
            data.decode("utf-8-sig")
            total += len(data)
            if total > LIMIT or len(z.filelist) >= 3000:
                raise ValueError("Snapshot too large")
            z.writestr(name, data)
    if buf.tell() > LIMIT:
        raise ValueError("Snapshot too large")
    return buf.getvalue()


def inspect_zip(payload, apply=False):
    if not 0 < len(payload) <= LIMIT:
        raise ValueError("Invalid archive size")
    result = dict(new=[], conflicts=[], identical=0, imported=0)
    additions = {}
    seen = set()
    with brain.LOCK, zipfile.ZipFile(io.BytesIO(payload)) as z:
        if not 1 <= len(z.filelist) <= 3000 or sum(i.file_size for i in z.filelist) > LIMIT:
            raise ValueError("Invalid contents")
        for info in z.filelist:
            name = info.filename
            path = destination(name)
            if name.casefold() in seen or info.compress_type not in (0, 8) or info.flag_bits & 1:
                raise ValueError("Ambiguous entry")
            seen.add(name.casefold())
            data = z.read(info)
            data.decode("utf-8-sig")
            if not path.exists():
                additions[name] = data
                result["new"].append(name)
            elif path.read_bytes() == data:
                result["identical"] += 1
            else:
                result["conflicts"].append(name)
        if apply:
            for name, data in additions.items():
                with destination(name).open("xb") as f:
                    f.write(data)
                result["imported"] += 1
    return result
