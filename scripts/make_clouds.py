"""Build local fog density fields in Blender's bundled OpenVDB."""
from pathlib import Path
import time
import numpy as np
import openvdb as vdb

assets = Path(__file__).resolve().parents[1] / 'assets'


def noise(res, periods, rng):
    # Smooth value noise. Interpolate each axis in turn to bound working memory.
    a = rng.standard_normal(tuple(p + 1 for p in periods), dtype=np.float32)
    for axis, (p, n) in enumerate(zip(periods, res)):
        t = np.arange(n, dtype=np.float32) * (p / n)
        i = t.astype(np.int32)
        t -= i
        t *= t * (3 - 2 * t)
        t = t.reshape([n if d == axis else 1 for d in range(3)])
        a = np.take(a, i, axis=axis) * (1 - t) + np.take(a, i + 1, axis=axis) * t
    return a


def cloud(name, seed, billow, dims):
    rng = np.random.default_rng(seed)
    sample = np.ogrid[tuple(slice(-1, 1, n * 1j) for n in dims)]
    x, y, z = [v.astype('f') for v in sample]
    edge = np.maximum(np.maximum(abs(x),abs(y)),abs(z))
    xx = x + 0.055 * noise(dims, (8,5,4), rng)
    yy = y + 0.09 * noise(dims, (6,4,3), rng)
    zz = z + 0.115 * noise(dims, (6,4,3), rng)
    density = 0.47 - (xx * 0.95)**2 - (yy * 1.16)**2 - ((zz + billow * .19) * 1.69)**2
    # Flat condensation base, irregular domes merging into the body.
    for j in range(19 if billow else 11):
        u = rng.uniform(-.72,.72)
        v = rng.uniform(-.45,.45)
        w = rng.uniform(-.14,.28) * billow
        t = rng.uniform(.38,.79) * (1.15 - abs(u) * .5)
        dome = .46 - ((xx - u) / (.54*t))**2 - ((yy - v) / (.92*t))**2 - ((zz - w) / (t * (0.68 + billow*.48)))**2
        density = np.maximum(density, dome)
    for octave, strength in enumerate([.29,.19,.12,.08,.055,.037]):
        periods = tuple(min(n-1, p*2**octave) for n,p in zip(dims,(7,4,3)))
        density += noise(dims, periods, rng) * strength
    if billow:
        density = np.minimum(density, (zz + .61) * 1.7)
    edge = np.clip((1.0 - edge) * 4, 0, 1)
    density = np.clip((density - .045) * 1.42, 0, 1)
    density *= density * (3 - 2*density) * edge**1.5
    density[density < .0007] = 0
    grid = vdb.FloatGrid()
    grid.name = 'density'
    grid.gridClass = vdb.GridClass.FOG_VOLUME
    grid.transform = vdb.createLinearTransform(voxelSize=1.0)
    grid.transform.postTranslate(tuple(-.5*(n-1) for n in dims))
    grid.copyFromArray(density)
    grid.prune()
    grid.saveFloatAsHalf = True
    # Integrate the Beer–Lambert term through the 3D field, toward the eastern sun.
    # The second path approximates light reaching the droplets from the open sky.
    grids = [grid]
    if billow:
        tau = np.zeros_like(density)
        for i in range(len(density)-2,-1,-1):
            upwind = tau[i+1] + density[i+1]
            lateral = .68*upwind + .32*np.roll(upwind,1,axis=0)
            tau[i] = .84*lateral + .16*np.roll(lateral,-1,axis=1)
        top = np.cumsum(density[:,:,::-1],axis=2)[:,:,::-1]
        light = np.exp(-tau*.092) * .83 + np.exp(-top*.063) * .17
        light[density<=0] = 0.
        direct = vdb.FloatGrid()
        direct.name = 'irradiance'
        direct.transform = grid.transform
        direct.copyFromArray(light)
        direct.prune()
        direct.saveFloatAsHalf = True
        grids.append(direct)
    vdb.write(str(assets / (name + '.vdb')), grids=grids)
    print(name, grid.evalActiveVoxelDim(), grid.activeVoxelCount(), time.perf_counter(), flush=True)



def veils():
    """Wind shear through shallow, partly evaporated layers of high cloud."""
    dims=(320,184,80)
    rng=np.random.default_rng(1378)
    x,y,z=[g.astype('f') for g in np.ogrid[tuple(slice(-1,1,n*1j) for n in dims)]]
    warp=noise(dims,(3,5,2),rng)
    drift=noise(dims,(8,7,4),rng)
    level=z-.36*y+.17*x+.125*warp+.071*drift
    filaments=.418+.66*noise(dims,(3,11,4),rng)+.25*drift
    for k,strength in enumerate((.47,.31,.185,.089,.056)):
        filaments+=strength*noise(dims,tuple(min(n-1,u*2**k) for n,u in zip(dims,(4,9,5))),rng)
    edge=np.maximum(abs(z),np.maximum(abs(x),abs(y)))
    fade=np.clip((1.-edge)*3.5,0,1)
    band=np.exp(-11.2*level**2)+.374*np.exp(-61*(level-.421)**2)
    density=np.clip(filaments*.49,0,1)**1.88*band*fade
    density[density < .003]=0
    grid=vdb.FloatGrid()
    grid.name='density'
    grid.gridClass=vdb.GridClass.FOG_VOLUME
    grid.transform=vdb.createLinearTransform(voxelSize=1.0)
    grid.transform.postTranslate(tuple(-.5*(n-1) for n in dims))
    grid.copyFromArray(density)
    grid.prune()
    grid.saveFloatAsHalf=True
    vdb.write(str(assets/'veil.vdb'),grids=[grid])
    print('veil',grid.evalActiveVoxelDim(),grid.activeVoxelCount(),flush=True)


if __name__ == '__main__':
    veils()
    cloud('mist_01', 1112, 0., (192, 116, 68))
    cloud('mist_02', 2130, 0., (192, 116, 68))
    cloud('cloud_01', 2212, 1., (256, 144, 96))
    cloud('cloud_02', 2214, 1., (256, 144, 96))
    cloud('cloud_03', 3257, 1., (256, 144, 96))

