import json
res = json.load(open('/data/results.json'))
raise ValueError(str(type(res)) + ' | ' + repr(res)[:1200])
