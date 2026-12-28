"""Illustrative sketch of the human approval gate. Not the production code.

The reviewer approves a fingerprint of the exact batch. Any change to an image
or caption after that changes the hash, and the publisher refuses.
"""
import hashlib
import json
from datetime import date
from pathlib import Path


class Refused(Exception):
    """Nothing was published."""


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def batch_fingerprint(batch: dict, folder: Path) -> str:
    payload = {
        "name": batch["name"],
        "posts": [
            {
                "id": p["id"],
                "caption": p["caption"],
                "images": [file_sha256(folder / img) for img in p["images"]],
                "verified_on": p.get("verified_on"),
            }
            for p in batch["posts"]
        ],
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()


def record_approval(batch: dict, folder: Path, shown_hash: str, approved_by: str) -> None:
    """Run only after the reviewer said yes to the batch whose hash they saw."""
    current = batch_fingerprint(batch, folder)
    if len(shown_hash) < 8 or not current.startswith(shown_hash.lower()):
        raise Refused("The hash the reviewer saw is not the current batch. Show it again.")
    (folder / "approval.json").write_text(json.dumps({
        "hash": current, "approved_by": approved_by, "approved_on": date.today().isoformat(),
    }))


def check_before_publish(batch: dict, folder: Path, today: date) -> None:
    approval_file = folder / "approval.json"
    if not approval_file.exists():
        raise Refused("No approval for this batch.")
    approval = json.loads(approval_file.read_text())
    if approval["hash"] != batch_fingerprint(batch, folder):
        raise Refused("Batch changed after approval. A new yes is needed.")
    for post in batch["posts"]:
        if post.get("verified_on") and post["verified_on"] != today.isoformat():
            raise Refused(f"{post['id']}: offers verified on {post['verified_on']}, not today.")
    if approval["approved_on"] != today.isoformat():
        raise Refused("Approval is from another day.")
