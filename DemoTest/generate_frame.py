# SPDX-License-Identifier: MIT
# Adapted from UT Starlink Signal Simulator, Copyright (c) 2023 Zacharias Komodromos.
import numpy as np

def generate_frame(rng, pss, sss):
    # Same modulation allocation as upstream genStrlkFrame: 4 PSK, 4 16QAM, 292 4QAM.
    symbols=np.empty((300,1024),np.complex128)
    symbols[:4]=np.exp(1j*np.pi/2*rng.integers(0,4,(4,1024)))
    levels=np.array([-3,-1,1,3])
    symbols[4:8]=(levels[rng.integers(0,4,(4,1024))]+1j*levels[rng.integers(0,4,(4,1024))])/np.sqrt(10)
    symbols[8:]=(2*rng.integers(0,2,(292,1024))-1+1j*(2*rng.integers(0,2,(292,1024))-1))/np.sqrt(2)
    symbols[:,[0,1,1022,1023]]=0
    wave=np.fft.ifft(symbols,axis=1)*32
    return np.r_[pss,sss,np.concatenate((wave[:,-32:],wave),axis=1).ravel(),np.zeros(1088)]
