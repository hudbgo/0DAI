
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import hashlib


@dataclass
class Document:

    text: str

    source: str

    category: str

    license: str

    language: str = "unknown"

    metadata: dict = field(default_factory=dict)

    created_at: str = field(
        default_factory=lambda:
        datetime.now(timezone.utc).isoformat()
    )

    @property
    def content_hash(self) -> str:

        return hashlib.sha256(
            self.text.encode("utf-8")
        ).hexdigest()

    def to_dict(self) -> dict:

        result = asdict(self)

        result["content_hash"] = self.content_hash

        return result
