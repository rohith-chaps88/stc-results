from results import parse
a=parse('12:30pm Minahan Shield (LOC 5) · Round 10 Ashburton Willows 3rds 160 v STC South Camberwell 3rds 161 STC South Camberwell 3rds won Scorecard on PlayHQ','https://www.playhq.com/example')
assert a['label']=='Won' and a['teams'][0]['score']=='161' and a['grade']=='Minahan Shield (LOC 5)'
b=parse('Carr Shield (LOC 8 South East · 36 overs) · Round 10 STC South Camberwell 5ths 194 v Richmond Union 5ths 195 Richmond Union 5ths won Scorecard on PlayHQ','https://invalid.example')
assert b['label']=='Lost' and b['link']=='' and b['teams'][0]['score']=='194'
assert not parse('Shield · Round 10 Other 100 v Rival 95 Other won','')
assert not parse('Shield · Round 10 STC South Camberwell v Rival','')
print('Parser tests passed')
