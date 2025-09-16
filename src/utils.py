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


def window_generator(signal, labels, window_size, step_size, label_position="mid"):
    """
    Generate overlapping signal windows and their associated labels.

    Parameters
    ----------
    signal : np.ndarray
        The input signal array.
    labels : np.ndarray
        Label array aligned with the signal.
    window_size : float
        Window size in seconds.
    step_size : float
        Step size between windows in seconds.
    label_position : str
        How to determine the label of a window:
        - mid: Use the label at the midpoint of the window
        - start: Use the first label in the window
        - end: Use the last label in the window
        Default is mid

    Yields
    ------
    Tuple[np.ndarray, Any]
        A tuple containing the windowed signal segment and its corresponding label.

    Raises
    ------
    ValueError
        If label_position is not 'mid', 'start', or 'end'.
    """

    window_size_points = int(window_size * cfg.TARGET_SR)
    step_size_points = int(step_size * cfg.TARGET_SR)

    for start in range(0, len(signal) - window_size_points + 1, step_size_points):
        end = start + window_size_points
        segment = signal[start:end]
        label_window = labels[start:end]

        if label_position == "mid":
            window_label = label_window[len(label_window) // 2]
        elif label_position == "start":
            window_label = label_window[0]
        elif label_position == "end":
            window_label = label_window[-1]
        else:
            raise ValueError("label_position must be 'mid', 'start', or 'end'")

        yield segment, window_label