#!/usr/bin/env python3
import json
from pathlib import Path
root=Path(__file__).parent
data=json.loads((root/'data/analysis.json').read_text())
(root/'data.js').write_text('window.POIDH_DATA = '+json.dumps(data,separators=(',',':'))+';\n')
print('wrote data.js', (root/'data.js').stat().st_size)
