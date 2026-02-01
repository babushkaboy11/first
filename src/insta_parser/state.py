import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Optional


@dataclass
class ParserState:
    input_index: int = 0
    stage_index: int = 0
    post_index: int = 0
    cursors: Dict[str, Optional[str]] = None

    def to_dict(self) -> Dict:
        data = asdict(self)
        data["cursors"] = data.get("cursors") or {}
        return data

    @classmethod
    def load(cls, path: str) -> "ParserState":
        file_path = Path(path)
        if not file_path.exists():
            return cls()
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        return cls(
            input_index=payload.get("input_index", 0),
            stage_index=payload.get("stage_index", 0),
            post_index=payload.get("post_index", 0),
            cursors=payload.get("cursors", {}),
        )

    def reset_stage(self) -> None:
        self.stage_index = 0
        self.post_index = 0

    def save(self, path: str) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
