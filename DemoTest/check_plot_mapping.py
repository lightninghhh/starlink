import json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scipy.signal import stft
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.plot_results import plot_results
from starlink_detector.create_detector import create_detector


def check_plot_mapping():
    """Check the arguments reaching each actual plotting API against known IQ."""
    fs=6000000.;fc=11325000000.;index=np.arange(4096)
    iq=(np.exp(2j*np.pi*index/32)*(1+.2*np.cos(2*np.pi*index/512))).astype(np.complex64)
    state=create_detector(fs,fc)
    frequency,time,z=stft(iq,fs=fs,window='hann',nperseg=1024,noverlap=512,return_onesided=False,boundary=None,padded=False)
    frequency=np.fft.fftshift(frequency)
    power=np.fft.fftshift(np.abs(z.astype(np.complex128))**2,axes=0)
    db=10*np.log10(np.maximum(power,1e-30))
    with tempfile.TemporaryDirectory(prefix='starlink_plot_mapping_') as folder:
        with patch('mpl_toolkits.mplot3d.axes3d.Axes3D.plot_surface',autospec=True) as surface,patch('matplotlib.axes.Axes.pcolormesh',autospec=True) as mesh,patch('matplotlib.figure.Figure.savefig',autospec=True) as save:
            result=plot_results(iq,fs,fc,state,folder)
        assert result['plotted'] and surface.call_count==1 and mesh.call_count==1 and save.call_count==2
        mesh_args=mesh.call_args.args
        np.testing.assert_array_equal(mesh_args[1],frequency/1e6)
        np.testing.assert_array_equal(mesh_args[2],time)
        np.testing.assert_array_equal(mesh_args[3],db.T)
        expected_x,expected_y=np.meshgrid(frequency[::8]/1e6,time)
        args=surface.call_args.args
        np.testing.assert_array_equal(args[1],expected_x)
        np.testing.assert_array_equal(args[2],expected_y)
        np.testing.assert_array_equal(args[3],db[::8].T)
        first=save.call_args_list[0].args[0];last=save.call_args_list[1].args[0]
        assert len(first.axes)==3 and len(last.axes)==1
        spectrum=first.axes[0].lines[0]
        np.testing.assert_array_equal(spectrum.get_xdata(),frequency/1e6)
        np.testing.assert_array_equal(spectrum.get_ydata(),10*np.log10(np.maximum(power.mean(axis=1),1e-30)))
        assert [(ax.get_xlabel(),ax.get_ylabel()) for ax in first.axes]==[('Baseband MHz','Relative power dB'),('Baseband MHz','Seconds from input start'),('Baseband MHz','Seconds')]
        assert first.axes[2].get_zlabel()=='Relative dB'
        assert last.axes[0].get_xlabel()=='Envelope periodicity frequency Hz'
        np.testing.assert_array_equal(last.axes[0].lines[0].get_xdata(),np.fft.fftfreq(65536,d=1/state['envelope_rate_hz'])[:32768])
    output=dict(passed=True,frequency_curve_exact=True,mesh_coordinates_and_power_exact=True,surface_coordinates_and_height_exact=True,axis_labels_checked=True,scope='plotting API mapping; no pixel-level rendering claim')
    (Path(__file__).parent/'plot_mapping.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    print('PLOT_MAPPING_PASSED')


if __name__=='__main__':check_plot_mapping()
