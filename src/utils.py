from pathlib import Path
import os

from scipy.signal import butter, filtfilt

from config import MainConfig as cfg



def create_export_dirs(output_dir: Path, noise: bool = False):
    """
    Create export directories for each label.

    Parameters
    ----------
    output_dir : Path
        The output directory where the export folders will be created.
    noise : bool
        Whether to include a 'noise' directory for noise samples.

    Returns
    -------
    None

    """
    labels = [k for k in cfg.LABELS_DICT.keys()]

    if noise:
        labels.append('X')

    for label in labels:
        label_dir = output_dir / label
        if not label_dir.exists():
            os.makedirs(label_dir, exist_ok=True)
            print(f'Created directory: {label_dir}')
        else:
            print(f'Directory already exists: {label_dir}')


def low_pass_filter(data, cutoff: float, fs: float):
    """
    Apply a low-pass Butterworth filter to the data.

    Parameters
    ----------
    data : np.ndarray
        The input data to be filtered.
    cutoff : float
        The cutoff frequency for the filter in Hz.
    fs : float
        The sampling frequency of the data in Hz.

    Returns
    -------
    np.ndarray
        The filtered data.
    """
    nyquist = 0.5 * fs
    normal_cutoff = cutoff / nyquist
    b, a = butter(4, normal_cutoff, btype='low', analog=False)
    filtered_data = filtfilt(b, a, data)
    return filtered_data
