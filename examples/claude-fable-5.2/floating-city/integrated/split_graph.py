"""Write a per-system subset of the integrated graph into each system folder (graph.json), for viewing one system at a time.
A subset holds the relationships tagged with that system, their endpoint twins, and containment among those twins. Quantities are unchanged."""
import json, os
here = os.path.dirname(os.path.abspath(__file__)); g = json.load(open(os.path.join(here, 'graph.json')))
tw = {t['$dtId']: t for t in g['digitalTwinsGraph']['digitalTwins']}; rels = g['digitalTwinsGraph']['relationships']
TAGS = {'energy': {'Energy', 'Electricity', 'Thermal'}, 'water': {'Water'}, 'waste': {'Waste'}, 'food': {'Food'}, 'materials': {'Materials'}}
for name, tags in TAGS.items():
    fl = [r for r in rels if r['$relationshipName'] == 'flowsTo' and tags & set(r['system'].split('; '))]
    ids = {r['$sourceId'] for r in fl} | {r['$targetId'] for r in fl}
    co = [r for r in rels if r['$relationshipName'] == 'contains' and r['$sourceId'] in ids and r['$targetId'] in ids]
    out = {'digitalTwinsFileInfo': g['digitalTwinsFileInfo'], 'digitalTwinsModels': g['digitalTwinsModels'],
           'digitalTwinsGraph': {'digitalTwins': [tw[i] for i in tw if i in ids], 'relationships': fl + co}}
    json.dump(out, open(os.path.join(here, '..', name, 'graph.json'), 'w'), indent=2)
    print(name, len(ids), 'twins', len(fl), 'flows', len(co), 'containments')
