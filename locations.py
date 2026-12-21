"""Read the packaged country-state-city data locally, without sending student details to a vendor."""
from importlib.metadata import distribution
import json
def build():
    base=distribution('country-state-city').locate_file('country_state_city/data')
    def read(name):
        with (base/(name+'.json')).open(encoding='utf8') as f:return json.load(f)
    names={x['isoCode']:x['name'] for x in read('country')}
    world={name:{} for name in names.values()}
    states={}
    for s in read('state'):
        cc=s['countryCode']
        if cc in names:
            states[cc,s['isoCode']]=world[names[cc]].setdefault(s['name'],set())
    for city in read('city'):
        cc=city['countryCode']
        if cc not in names:continue
        group=states.get((cc,city['stateCode']))
        if group is None and cc=='IN':group=states['IN','DH']
        if group is None:
            group=world[names[cc]].setdefault('Other / no state',set())
        group.add(city['name'])
    for regions in world.values():
        if not regions:regions['Not applicable']=set()
    return world
WORLD=build()
def choices(country='',state=''):
    if not country:return sorted(WORLD)
    regions=WORLD.get(country,{})
    if not state:return sorted(regions)
    return sorted(regions.get(state,()))
