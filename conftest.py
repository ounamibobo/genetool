# 使 pytest 在未执行 `pip install -e .` 时也能导入 src 下的 genetool 包
import sys
from pathlib import Path

SRC = Path(__file__).parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
