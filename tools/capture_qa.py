"""Audit a recorded RGB–Depth–FLS batch and optionally publish a local snapshot."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile
from zipfile import ZipFile

import numpy as np

WATERS = {'W0', 'W1', 'W2', 'W3'}
SENSORS = {'RGBLeft', 'Depth', 'Sonar'}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def close(a, b):
    return np.allclose(a,b,rtol=0,atol=1e-5)


def rigid(value):
    a=np.asarray(value, dtype=float)
    require(a.shape == (4,4) and np.isfinite(a).all(), 'invalid transform')
    r=a[:3,:3]
    require(close(a[3],[0,0,0,1]) and close(r.T@r,np.eye(3)) and close(np.linalg.det(r),1),
            'transform is not right-handed rigid')
    return a


def validate_frame(payload, frame):
    cal = frame['calibration']
    w,h = cal['width'],cal['height']
    focal = w/(2*np.tan(np.deg2rad(cal['horizontal_fov_deg'])/2))
    require(w>0 and h>0 and np.isfinite(focal) and focal>0 and
            close(cal['K'],[[focal,0,w/2],[0,focal,h/2],[0,0,1]]), 'pinhole calibration mismatch')
    grid=cal['sonar_grid']
    require(0 <= grid['range_min_m'] < grid['range_max_m'] and
            close(grid['range_bin_spacing_m']*grid['range_bins'], grid['range_max_m']-grid['range_min_m']) and
            close(grid['azimuth_bin_spacing_deg']*grid['azimuth_bins'],grid['azimuth_deg']), 'FLS bin metadata mismatch')
    require(isinstance(frame['tick'],int) and frame['tick']>=0, 'missing simulator tick')
    pose=rigid(frame['pose'])
    body,world = (frame[key] for key in ('T_body_from_sensor','T_world_from_sensor'))
    require(set(body) == set(world) == SENSORS, 'missing sensor transform')
    for key in SENSORS:
        require(close(pose @ rigid(body[key]),rigid(world[key])), f'{key} transform chain mismatch')
    require(close(world['RGBLeft'],world['Depth']) and
            close(np.asarray(world['Sonar']) @ rigid(frame['T_fls_from_rgb']),world['RGBLeft']),
            'sensor relative alignment mismatch')
    require(close(np.linalg.norm(np.asarray(frame['T_fls_from_rgb'])[:3,3]),.1),
            'fixed 0.10 m rig baseline mismatch')
    with np.load(io.BytesIO(payload),allow_pickle=False) as data:
        raw,rgb,depth,valid,sonar = (data[k] for k in
            ('depth_raw_bgra','rgb_bgra','depth_axial_m','depth_valid_256m','sonar'))
        require(raw.shape == rgb.shape == (h,w,4) and raw.dtype == rgb.dtype == np.uint8,
                'RGB or raw-depth shape/type mismatch')
        require(depth.shape == valid.shape == (h,w) and valid.dtype == np.bool_,
                'decoded depth or depth-mask shape/type mismatch')
        require(sonar.shape == (grid['range_bins'],grid['azimuth_bins']) and
                np.isfinite(sonar).all() and (sonar>=0).all(), 'invalid FLS array')
        require(close(pose,data['pose']), 'array pose/metadata mismatch')
        px=raw.astype(np.uint32)
        expected=(px[:,:,2]+256*px[:,:,1]+65536*px[:,:,0])*(1000./(256**3-1))
        require(np.array_equal(expected,depth) and np.array_equal(valid,np.isfinite(depth)&(depth>0)&(depth<256))
                and valid.any(), 'depth decoding or valid mask mismatch')
        pair = dict(pose=pose, depth=sha256(raw.tobytes()).hexdigest(),
                    fls=sha256(sonar.tobytes()).hexdigest(), rgb=sha256(rgb.tobytes()).hexdigest())
        return pair, bool((sonar<=.003).all())


def audit(archive):
    files=archive.namelist()
    require(len(set(files))==len(files), 'archive contains duplicate names')
    manifest=json.loads(archive.read('manifest.json'))
    require(manifest['schema']==1 and len(manifest['samples'])>0,'empty or unsupported manifest')
    rows, pairs, facilities, tracks = [], defaultdict(dict), {}, {}
    seen={}
    for row in manifest['samples']:
        track,station,water,split,facility=(row[k] for k in ('track','station','water','split','facility'))
        require(water in WATERS and split in ('train','val','test'), 'unknown water or split')
        require(facilities.setdefault(facility,split)==split and tracks.setdefault(track,(facility,split))==(facility,split),
                'trajectory or facility crosses splits')
        name=row['path']
        require(PurePosixPath(name).name==name and name.endswith('.npz') and '\\' not in name and ':' not in name,
                'expected a plain NPZ filename')
        require(name not in seen,'a recording was listed more than once')
        payload=archive.read(name)
        checksum=sha256(payload).hexdigest()
        require(row['sha256']==checksum, f'{name}: file hash mismatch')
        pair,weak=validate_frame(payload,row['frame'])
        group=pairs[track,station]
        require(water not in group,'duplicate trajectory/station/water')
        group[water]=pair
        seen[name]=checksum
        rows.append(dict(row,weak_echo=weak))
    require(set(files)==set(seen)|{'manifest.json'},'unindexed ZIP content')
    for key, group in pairs.items():
        require(group.keys()==WATERS, f'{key}: incomplete W0–W3 group')
        ref=group['W0']
        for water in ('W1','W2','W3'):
            a=group[water]
            require(close(a['pose'],ref['pose']) and a['depth']==ref['depth'] and a['fls']==ref['fls'],
                    f'{key}/{water}: geometry or sonar differs from W0')
            require(a['rgb']!=ref['rgb'],f'{key}/{water}: RGB did not change')
    report=dict(status='passed',source=manifest['source'],samples=len(rows),paired_stations=len(pairs),
                by_split=dict(Counter(r['split'] for r in rows)),weak_echo_samples=sum(r['weak_echo'] for r in rows))
    return report,rows


def release(archive, destination, report, rows):
    parent=destination.resolve().parent
    if destination.exists():
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(prefix='.capture-release-',dir=parent) as staging:
        out=Path(staging)/'snapshot'
        out.mkdir()
        for row in rows:
            name=row['path']
            target=out/name
            with archive.open(name) as src,target.open('xb') as dst:
                shutil.copyfileobj(src,dst)
            require(sha256(target.read_bytes()).hexdigest()==row['sha256'], f'{name}: copied hash mismatch')
        (out/'samples.jsonl').write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows),encoding='utf8')
        (out/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        out.rename(destination.resolve())


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--publish',type=Path,help='Create a new local snapshot after all checks pass')
    args=parser.parse_args()
    try:
        with ZipFile(args.archive) as archive:
            report,rows=audit(archive)
            if args.publish:
                release(archive,args.publish,report,rows)
    except (ValueError,KeyError,OSError) as exc:
        parser.exit(1,f'Audit failed: {exc}\n')
    print(json.dumps(report,indent=2))
