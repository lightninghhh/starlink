import numpy as np

def resolve_numpy_class(self, module, name):
    """Allow only NumPy array reconstruction; reject every other pickle global."""
    allowed={('numpy','ndarray'):np.ndarray,('numpy','dtype'):np.dtype}
    for prefix in ['numpy.core.multiarray','numpy._core.multiarray']:
        allowed[(prefix,'_reconstruct')]=np._core.multiarray._reconstruct
        allowed[(prefix,'scalar')]=np._core.multiarray.scalar
    if (module,name) not in allowed:
        raise ValueError('unsupported pickle global: '+module+'.'+name)
    return allowed[(module,name)]
