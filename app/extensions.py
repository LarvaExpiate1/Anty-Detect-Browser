"""Firefox extensions (.xpi / .zip) unpacked into extensions/<id>/ and loaded into profiles."""
from __future__ import annotations

import json
import re
import shutil
import zipfile
from pathlib import Path
from typing import Any, Dict, List

from . import paths


def _manifest(d: Path) -> Dict[str, Any]:
    try:
        return json.loads((d / "manifest.json").read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return {}


def _localized(d: Path, value: str, manifest: Dict[str, Any]) -> str:
    m = re.fullmatch(r"__MSG_(.+)__", value or "")
    if not m:
        return value
    key = m.group(1)
    for loc in (manifest.get("default_locale"), "ru", "en", "en_US"):
        if not loc:
            continue
        try:
            msgs = json.loads((d / "_locales" / loc / "messages.json").read_text(encoding="utf-8-sig"))
            for k, v in msgs.items():
                if k.lower() == key.lower():
                    return v.get("message", value)
        except Exception:  # noqa: BLE001
            continue
    return key


def list_extensions(disabled: List[str]) -> List[Dict[str, Any]]:
    out = []
    for d in sorted(p for p in paths.EXTENSIONS_DIR.iterdir() if p.is_dir()):
        m = _manifest(d)
        if not m:
            continue
        out.append({"id": d.name, "name": _localized(d, m.get("name", d.name), m),
                    "version": m.get("version", ""),
                    "description": _localized(d, m.get("description", ""), m)[:200],
                    "enabled": d.name not in disabled})
    return out


def install(src: Path) -> Dict[str, Any]:
    if not zipfile.is_zipfile(src):
        raise ValueError("Это не .xpi/.zip архив расширения")
    ext_id = re.sub(r"[^\w.-]+", "_", src.stem)[:60] or "extension"
    dest = paths.EXTENSIONS_DIR / ext_id
    if dest.exists():
        shutil.rmtree(dest)
    root = dest.resolve()
    with zipfile.ZipFile(src) as z:
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if root in target.parents:
                z.extract(info, dest)
    if not _manifest(dest):
        shutil.rmtree(dest, ignore_errors=True)
        raise ValueError("В архиве нет manifest.json: это не расширение Firefox")
    return {"id": ext_id}


def remove(ext_id: str) -> None:
    d = (paths.EXTENSIONS_DIR / ext_id).resolve()
    if paths.EXTENSIONS_DIR.resolve() in d.parents:
        shutil.rmtree(d, ignore_errors=True)


def enabled_dirs(disabled: List[str]) -> List[str]:
    return [str(paths.EXTENSIONS_DIR / e["id"]) for e in list_extensions(disabled) if e["enabled"]]
