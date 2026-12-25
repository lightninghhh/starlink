import pickle
from resolve_numpy_class import resolve_numpy_class
import numpy as np

def load_recorded_envelope(path):
    """Read the published object NPY via a restricted NumPy-only unpickler."""
    restricted=type('RestrictedNumpyUnpickler',(pickle.Unpickler,),{'find_class':resolve_numpy_class})
    with open(path,'rb') as f:
        version=np.lib.format.read_magic(f)
        if version==(1,0):shape,order,dtype=np.lib.format.read_array_header_1_0(f)
        else:shape,order,dtype=np.lib.format.read_array_header_2_0(f)
        if shape!=() or not dtype.hasobject:raise ValueError('unexpected dataset wrapper')
        obj=restricted(f).load().item()
    if not isinstance(obj,dict):raise ValueError('dictionary required')
    env=np.asarray(obj['envelope'])
    if env.ndim!=1 or env.dtype.kind not in 'fi' or not np.isfinite(env).all():raise ValueError('invalid real envelope')
    return obj
