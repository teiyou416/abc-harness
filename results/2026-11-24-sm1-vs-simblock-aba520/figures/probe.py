import json, abcplot
with open('/data/results.json') as f:
    data = json.load(f)
s = abcplot.summary('attacker_revenue_share')
raise SystemExit('RESULTS_TYPE=%s LEN=%s FIRST=%s || SUMMARY_TYPE=%s REPR=%s' % (
    type(data).__name__, len(data), repr(data[0])[:900], type(s).__name__, repr(s)[:900]))