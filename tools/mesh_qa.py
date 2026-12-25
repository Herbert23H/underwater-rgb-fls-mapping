"""Generate a small procedural inspection asset and inspect GLB triangle meshes."""
import argparse
import json
from pathlib import Path
import struct

import numpy as np
import trimesh


def gltf_json(path):
    with path.open('rb') as stream:
        magic, version, length, size, kind = struct.unpack('<4sIIII', stream.read(20))
        if magic != b'glTF' or version != 2 or length != path.stat().st_size or kind != 0x4E4F534A:
            raise ValueError('Expected a valid GLB 2.0 header with a JSON chunk')
        return json.loads(stream.read(size))


def inspect(path, expected, tolerance):
    model = gltf_json(path)
    scene = trimesh.load_scene(path, process=False)
    if scene.is_empty:
        raise ValueError('No mesh in the scene')
    issues, warnings = [], []
    faces = 0
    for name, mesh in scene.geometry.items():
        if not isinstance(mesh, trimesh.Trimesh) or not len(mesh.faces):
            issues.append(f'{name}: missing triangle faces')
            continue
        faces += len(mesh.faces)
        if not np.isfinite(mesh.vertices).all():
            issues.append(f'{name}: nonfinite vertices')
        if np.any(mesh.area_faces <= 1e-12):
            issues.append(f'{name}: zero or near-zero area triangles')
        if not mesh.is_winding_consistent:
            warnings.append(f'{name}: inconsistent triangle winding')
    authored = [p.get('attributes', {}) for m in model.get('meshes', []) for p in m['primitives']]
    bounds = scene.bounds
    extent = bounds[1] - bounds[0]
    if not np.isfinite(bounds).all() or not faces:
        raise ValueError('Mesh has no finite triangle bounds')
    if expected is not None and np.any(np.abs(extent - expected) > tolerance):
        issues.append('World-space extent outside expected dimensions and tolerance')
    return dict(asset=path.name, passed=not issues, meshes=len(scene.geometry),
                instances=len(scene.graph.nodes_geometry), triangles=faces,
                extent_m=extent.tolist(), bounds_m=bounds.tolist(),
                expected_extent_m=expected, tolerance_m=tolerance,
                primitive_attributes=dict(total=len(authored),
                    normals=sum('NORMAL' in a for a in authored),
                    uv0=sum('TEXCOORD_0' in a for a in authored)),
                issues=issues, warnings=warnings)


def generate(path):
    # A miniature reproducible analogue of the hollow industrial culvert.
    mesh = trimesh.creation.annulus(r_min=1., r_max=1.15, height=4., sections=64)
    mesh.visual.face_colors = [136, 155, 157, 255]
    with path.open('xb') as stream:
        stream.write(mesh.export(file_type='glb'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    make = sub.add_parser('generate')
    make.add_argument('output', type=Path)
    check = sub.add_parser('check')
    check.add_argument('glb', type=Path)
    check.add_argument('--extent-m', nargs=3, type=float)
    check.add_argument('--tolerance-m', type=float, default=.02)
    args = parser.parse_args()
    if args.action == 'generate':
        generate(args.output)
        return 0
    dimensions = args.extent_m
    if (not np.isfinite(args.tolerance_m) or args.tolerance_m < 0 or
            (dimensions is not None and (not np.isfinite(dimensions).all() or min(dimensions) <= 0))):
        parser.error('Expected positive finite dimensions and nonnegative finite tolerance')
    result = inspect(args.glb, dimensions, args.tolerance_m)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
