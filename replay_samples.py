"""Evaluate recorded metric depths and export a colored PLY from one sample."""
import argparse
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np


def valid(depth):
    return np.isfinite(depth) & (depth > 0)


def export(path, sample):
    depth = sample["depth_rgb_fls"]
    keep = valid(depth) & (depth <= 16)
    v, u = np.nonzero(keep)
    k = sample["intrinsics"]
    rays = np.stack(((u-k[0,2])/k[0,0],(v-k[1,2])/k[1,1],np.ones(len(u))),axis=1)
    pose = sample["camera_to_world"]
    points = (rays*depth[keep,None]) @ pose[:3,:3].T + pose[:3,3]
    result = np.empty(len(u),dtype=[("xyz","<f4",(3,)),("rgb","u1",(3,))])
    result["xyz"], result["rgb"] = points, sample["rgb"][keep]
    header = (
        f"ply\nformat binary_little_endian 1.0\nelement vertex {len(u)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n"
    )
    with path.open("wb") as stream:
        stream.write(header.encode("ascii"))
        result.tofile(stream)


def run(path, output, select):
    print(f"{'sample':22} {'pixels':>8} {'RGB-only':>10} {'RGB–FLS':>10}")
    wrote = False
    sums, count = np.zeros(2), 0
    with ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith(".npz"):
                continue
            with np.load(io.BytesIO(archive.read(name)),allow_pickle=False) as sample:
                gt, a, b = (sample[key] for key in ("depth_gt","depth_rgb","depth_rgb_fls"))
                mask = valid(gt) & (gt >= .5) & (gt <= 16) & valid(a) & valid(b)
                n = int(mask.sum())
                if n:
                    errors = np.array([np.sum(np.abs(pred[mask]-gt[mask])/gt[mask]) for pred in (a,b)])
                    sums += errors
                    count += n
                    print(f"{name:22} {n:8d} {errors[0]/n:10.4f} {errors[1]/n:10.4f}")
                if output is not None and not wrote and (select is None or name == select):
                    export(output,sample)
                    wrote = True
    if count:
        print(f"{'Sample pixel average':22} {count:8d} {sums[0]/count:10.4f} {sums[1]/count:10.4f}")
    if output is not None and not wrote:
        raise ValueError(f"No matching sample for {select!r}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--ply",type=Path)
    parser.add_argument("--sample",default="reef-01.npz")
    args = parser.parse_args()
    run(args.archive,args.ply,args.sample)
