"""Run inside UE Editor Python with a JSON job specified by UNDERWATER_UE_IMPORT_JOB."""
import json
import math
import os
from pathlib import Path

import unreal


def run(job):
    destination=job['destination']
    if not destination.startswith('/Game/') or destination=='/Game/':
        raise ValueError('Choose a project content subfolder under /Game/')
    if not job['assets'] or not math.isfinite(job['tolerance_m']) or job['tolerance_m']<0:
        raise ValueError('Expected at least one asset and a finite nonnegative tolerance')
    tasks=[]
    for item in job['assets']:
        source=Path(item['glb']).resolve(strict=True)
        if source.suffix.lower()!='.glb':
            raise ValueError(f'Expected GLB: {source.name}')
        dims=item['expected_ue_extent_m']
        if len(dims)!=3 or not all(math.isfinite(v) and v>0 for v in dims):
            raise ValueError(f'Expected three positive UE axis dimensions for {source.name}')
        task=unreal.AssetImportTask()
        for key,value in dict(filename=str(source),destination_path=destination,
                              automated=True,replace_existing=False,save=False).items():
            task.set_editor_property(key,value)
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    results=[]
    for item,task in zip(job['assets'],tasks):
        meshes=[obj for obj in task.get_objects() if isinstance(obj,unreal.StaticMesh)]
        if len(meshes)!=1:
            raise ValueError(f"Expected one static mesh for {Path(item['glb']).name}")
        mesh=meshes[0]
        extent=mesh.get_bounds().box_extent
        dimensions=[2*float(getattr(extent,axis))/100 for axis in ('x','y','z')]
        expected=item['expected_ue_extent_m']
        passed=mesh.get_num_sections(0)>0 and all(
            abs(actual-required)<=job['tolerance_m'] for actual,required in zip(dimensions,expected))
        results.append(dict(asset=mesh.get_path_name(),extent_m=dimensions,passed=passed))
    with Path(job['report']).open('x',encoding='utf8') as stream:
        json.dump(results,stream,indent=2)
    if not all(row['passed'] for row in results):
        raise ValueError('Mesh import bounds/sections did not pass validation; see report')


if __name__ == '__main__':
    run(json.loads(Path(os.environ['UNDERWATER_UE_IMPORT_JOB']).read_text(encoding='utf8')))
