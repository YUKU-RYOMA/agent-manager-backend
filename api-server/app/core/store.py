from collections import defaultdict
from typing import Any

store: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
events: dict[str, list[dict[str, Any]]] = defaultdict(list)
