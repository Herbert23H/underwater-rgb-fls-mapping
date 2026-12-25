"""Generate an offline candidate plan and W0–W3 capture queue in local NWU meters."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def intersects(start, end, lo, hi):
    """Segment vs axis-aligned box using a parametric slab test."""
    near, far = 0., 1.
    for a, b, low, high in zip(start, end, lo, hi):
        delta = b - a
        if abs(delta) < 1e-10:
            if not low <= a <= high:
                return False
            continue
        enter, leave = sorted(((low - a) / delta, (high - a) / delta))
        near, far = max(near, enter), min(far, leave)
        if near > far:
            return False
    return True


def make_plan(site):
    routes, rejected = [], []
    boxes = np.asarray(site['obstacles_m'], float).reshape(-1,2,3)
    lo, hi = np.asarray(site['bounds_m'], float)
    margin = float(site['clearance_m'])
    samples = site['stations_per_route']
    if (not np.isfinite(np.r_[boxes.ravel(), lo, hi, margin]).all()
            or margin < 0 or np.any(hi-lo <= 2*margin)
            or np.any(boxes[:,1] < boxes[:,0]) or not isinstance(samples,int) or samples < 2):
        raise ValueError('Invalid search bounds, obstacles, clearance or station count')
    families, identifiers = {}, set()
    for target in site['targets']:
        key, group, split = (target[k] for k in ('id','facility','split'))
        if key in identifiers or split not in ('train','val','test') or families.setdefault(group,split)!=split:
            raise ValueError('Duplicate target or facility split conflict')
        identifiers.add(key)
        aim = np.asarray(target['xyz_m'],float)
        if aim.shape != (3,) or not np.isfinite(aim).all() or np.any((aim < lo) | (aim > hi)):
            raise ValueError('Target must be inside the site bounds')
        for strategy in ('A','B','C'):
            route_id = f'{key}-{strategy}'
            reasons = []
            for bearing in np.radians([0,90,180,270]):
                forward = np.array([np.cos(bearing),np.sin(bearing),0.])
                side = np.array([-forward[1],forward[0],0.])
                t = np.linspace(-1,1,61)[:,None]
                path = aim - 5*forward + 2*t*side
                if strategy == 'B':
                    path[:,2] += 1.0 + .5*t[:,0]
                if strategy == 'C':
                    path += (1-t*t)*forward
                if np.any((path < lo+margin) | (path > hi-margin)):
                    reasons.append('bounds')
                    continue
                if any(intersects(a,b,blo-margin,bhi+margin)
                       for a,b in zip(path[:-1],path[1:]) for blo,bhi in boxes):
                    reasons.append('clearance')
                    continue
                if any(intersects(a,aim,blo,bhi) for a in path for blo,bhi in boxes):
                    reasons.append('line_of_sight')
                    continue
                if (np.linalg.norm(aim-path,axis=1)>10).any():
                    reasons.append('range')
                    continue
                if any(np.mean(np.linalg.norm(path-np.asarray(r['path_m']),axis=-1))<.5 for r in routes):
                    reasons.append('near_duplicate')
                    continue
                indices = np.linspace(0,len(path)-1,samples).round().astype(int)
                if len(set(indices)) != samples:
                    raise ValueError('Station count exceeds path support')
                stations = []
                for i in indices:
                    dx, dy, dz = aim - path[i]
                    stations.append(dict(xyz_m=path[i].tolist(),
                        yaw_deg=float(np.degrees(np.arctan2(dy,dx))),
                        pitch_deg=float(np.degrees(np.arctan2(dz,np.hypot(dx,dy))))))
                routes.append(dict(id=route_id, facility=group, split=split, strategy=strategy,
                                   path_m=path.tolist(), stations=stations))
                break
            else:
                rejected.append(dict(id=route_id,reasons=reasons))
    queue = [dict(route=r['id'], water=f'W{w}', split=r['split'], state='planned')
             for r in routes for w in range(4)]
    return dict(coordinates='NWU meters, pitch up, body mount adjustment not applied',
                scope='offline candidate geometry', routes=routes, rejected=rejected, queue=queue)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    content = args.site.read_bytes()
    result = make_plan(json.loads(content))
    result['site_sha256'] = hashlib.sha256(content).hexdigest()
    with args.output.open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    print(f"{len(result['routes'])} candidates, {len(result['rejected'])} rejected, {len(result['queue'])} queued")
