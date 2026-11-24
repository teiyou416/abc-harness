import json
import abcplot

abcplot.use_style()
fig = abcplot.figure()

data = json.load(open("/data/results.json"))
s = abcplot.summary("attacker_revenue_share")
raise Exception("TYPE=%s DATA=%s SUMMARY=%s" % (type(data), repr(data)[:1800], repr(s)[:1800]))
