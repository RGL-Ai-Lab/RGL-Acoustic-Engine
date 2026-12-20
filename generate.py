import argparse,json
from preset import settings,preset,PROFILES
p=argparse.ArgumentParser(description='Generate EasyEffects output preset JSON')
p.add_argument('profile',choices=PROFILES)
p.add_argument('--volume',type=int,choices=range(101),default=35,metavar='0..100')
a=p.parse_args()
print(json.dumps(preset(settings(a.profile),a.volume),indent=2))
