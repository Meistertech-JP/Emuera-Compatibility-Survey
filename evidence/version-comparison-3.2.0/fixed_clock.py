"""Run a zipapp directly with a fixed local wall clock for clock-only controls."""
import datetime
import hashlib
from pathlib import Path
import runpy
import sys

app=Path(sys.argv[1]).resolve()
if hashlib.sha256(app.read_bytes()).hexdigest() not in (
        "0774be7754c861ad67930548a8cbb3746b7a41dfa7b12a362f9928b770ac9d1c",
        "2e06e83a32eb12425c58f04f552d41ec2a02de3eb7ada7079168f59616d32bca"):
    raise SystemExit("Unrecognized zipapp")
sys.path.insert(0,str(app))
from pyemuera import outputlog
assert str(app).lower() in str(outputlog.__file__).lower()

class FixedDatetime(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        instant=cls(2026,12,3,12,34,56,789000)
        return instant if tz is None else instant.replace(tzinfo=datetime.timezone.utc).astimezone(tz)

datetime.datetime=FixedDatetime
sys.argv=sys.argv[1:]
runpy.run_path(str(app),run_name="__main__")
