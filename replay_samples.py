"""Evaluate recorded metric depths and export a colored PLY from one or more views."""
import argparse
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np


def valid(depth):
    return np.isfinite(depth) & (depth > 0)


def backproject(sample):
    depth = sample["depth_rgb_fls"]
    keep = valid(depth) & (depth <= 16)
    v, u = np.nonzero(keep)
    k = sample["intrinsics"]
    rays = np.stack(((u-k[0,2])/k[0,0],(v-k[1,2])/k[1,1],np.ones(len(u))),axis=1)
    pose = sample["camera_to_world"]
    points = (rays*depth[keep,None]) @ pose[:3,:3].T + pose[:3,3]
    return points, sample["rgb"][keep]


def export(path, points, colors):
    result = np.empty(len(points),dtype=[("xyz","<f4",(3,)),("rgb","u1",(3,))])
    result["xyz"], result["rgb"] = points, colors
    header = (
        f"ply\nformat binary_little_endian 1.0\ncomment world coordinates in meters\nelement vertex {len(points)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n"
    )
    with path.open("wb") as stream:
        stream.write(header.encode("ascii"))
        result.tofile(stream)


def run(path, output, select, *, scene=None, voxel_size=.01):
    print(f"{'sample':22} {'pixels':>8} {'RGB-only':>10} {'RGB–FLS':>10}")
    clouds = []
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
                if scene is not None:
                    selected = Path(name).name.startswith(f"{scene}-")
                else:
                    selected = name == select or (select is None and not clouds)
                if output is not None and selected:
                    clouds.append(backproject(sample))
    if count:
        print(f"{'Sample pixel average':22} {count:8d} {sums[0]/count:10.4f} {sums[1]/count:10.4f}")
    if output is not None:
        if not clouds:
            raise ValueError(f"No matching sample for {(scene or select)!r}.")
        points = np.concatenate([xyz for xyz, _ in clouds])
        colors = np.concatenate([rgb for _, rgb in clouds])
        if scene is not None:
            voxels = np.floor(points / voxel_size).astype(np.int64)
            _, keep = np.unique(voxels, axis=0, return_index=True)
            points, colors = points[keep], colors[keep]
        export(output, points, colors)
        print(f"Wrote {len(points):,} colored points from {len(clouds)} views to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--ply",type=Path)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--sample", help="NPZ member to export (default: reef-01.npz).")
    sources.add_argument("--scene", choices=("reef", "helicopter"),
                         help="Register and merge the three archived views of a scene.")
    parser.add_argument("--voxel-size", type=float, default=.01,
                        help="Voxel edge length in meters for --scene (default: 0.01).")
    args = parser.parse_args()
    if args.scene and args.ply is None:
        parser.error("--scene requires --ply")
    if not np.isfinite(args.voxel_size) or args.voxel_size <= 0:
        parser.error("--voxel-size must be finite and greater than zero")
    run(args.archive, args.ply, args.sample or "reef-01.npz",
        scene=args.scene, voxel_size=args.voxel_size)
