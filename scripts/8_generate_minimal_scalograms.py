import os
import numpy as np
import pandas as pd
from scipy.signal import get_window
import pywt 

####################
#      Setup       #
####################
from pathlib import Path
FILE_PATH = Path(__file__).absolute()
FILE_DIR = FILE_PATH.parent
PROJECT_DIR = FILE_DIR.parent

import sys
SRC_DIR = PROJECT_DIR / 'src'
sys.path.append(str(SRC_DIR))

from config import MainConfig as cfg
from utils import create_export_dirs, window_generator


SCALES = np.arange(1, 128, 2)
LABEL_MAP_REVERSED = {v: k for k, v in cfg.LABEL_MAP.items()}


def calculate_minimal_scalogram(data, window_size, step_size, wavelet="cmor3.0-1.0", scales=SCALES):
    """
    Calculate the minimal scalogram of the input data using continuous wavelet transform (CWT).

    This function:
    1. splits the signal into overlapping windows.
    2. Applies a Hann window to each segment.
    3. Computes the CWT coefficients for the given wavelet and scales.
    4. Reduces dimensionality by averaging wavelet magnitudes across time.
    5. Converts the signal to decibel (logarithmic) scale.

    Parameters
    ----------
    data : np.ndarray
        The input signal array.
    window_size : float
        Window length in seconds
    step_size : float
        The step size (in seconds) for moving the window.
    wavelet : str
        Type of wavelet to use for CWT. Default is "cmor3.0-1.0" (works well for vibration data)
    scales : np.ndarray
        Array of scales for CWT. Default=SCALES (defined above). Change to change resolution.

    Returns
    -------
    np.ndarray
        The 2D minimal scalogram (scales x frames) in decibel units.
    """

    window_length = int(window_size * cfg.TARGET_SR)
    step_length = int(step_size * cfg.TARGET_SR)
    window = get_window("hann", window_length)

    scalogram = []
    for start in range(0, len(data) - window_length, step_length):
        segment = data[start:start + window_length] * window
        coeffs, _ = pywt.cwt(segment, scales, wavelet, sampling_period=1 / cfg.TARGET_SR)
        wavelet_magnitude = np.abs(coeffs)
        reduced_features = np.mean(wavelet_magnitude, axis=1)
        scalogram.append(reduced_features)

    return 10 * np.log10(np.array(scalogram).T + 1e-10)


def normalise_scalogram(S):
    """
    Normalise a scalogram to the range [0, 1].

    Parameters
    ----------
    S : np.ndarray
        The input scalogram to normalise.

    Returns
    -------
    np.ndarray
        The normalised scalogram.
    """
    return (S - S.min()) / (S.max() - S.min())


def generate_training_scalograms(input_dir, output_dir, window_size=12.0, step_size=0.5, window_size_minimal=0.05, step_size_minimal=0.03, label_position="mid"):
    """
    Generate training scalograms from the input directory and save them as .npy files

    This function:
    1. Iterates over labelled vibration data files.
    2. Extracts overlapping windows from each signal.
    3. Computes the scalograms using wavelet transform.
    4. Normalises the scalograms.
    5. Saves them into class-specific directories.

    Parameters
    ----------
    input_dir : Path
        The directory containing the input .csv files.
    output_dir : Path
        The directory where the output .npy files will be saved.
    window_size : float
        The size of the window for segmenting the signal (in seconds).
    step_size : float
        The step size for moving the window (in seconds).
    window_size_minimal : float
        The size of the window to calculate cwt over (in seconds).
    step_size_minimal : float
        The step size for the window when calculating cwt (in seconds).
    label_position : str
        The position of the label within the window ('mid', 'start', 'end').

    Returns
    -------
    None
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    create_export_dirs(output_dir, noise=True)

    counter = {label: 0 for label in cfg.LABEL_MAP.keys()}

    for label in os.listdir(input_dir):
        current_dir = input_dir / label
        for file in os.listdir(current_dir):
            df = pd.read_csv(current_dir / file)
            A_x, labels = df["A_x"].values, df["label"].values

            for segment, window_label in window_generator(A_x, labels, window_size, step_size, label_position):
                S = calculate_minimal_scalogram(segment, window_size_minimal, step_size_minimal)
                S = normalise_scalogram(S)

                saving_dir = output_dir / LABEL_MAP_REVERSED[window_label]
                idx = counter[LABEL_MAP_REVERSED[window_label]]
                np.save(saving_dir / f"{idx}.npy", S)
                counter[LABEL_MAP_REVERSED[window_label]] += 1

        print(f"Completed processing label: {label}")
    print("Training spectrogram generation completed.")


def generate_evaluation_scalograms(input_dir, output_dir, window_size=12.0, step_size=0.5, window_size_minimal=0.05, step_size_minimal=0.03, label_position="mid"):
    """
    Generate minimal scalograms for evaluation with per-sample organisation.

    This functions:
    1. Iterates over labelled vibration data files.
    2. Extracts windows and computes scalograms.
    3. Normalises the scalograms.
    4. Saves the scalograms for each input sample into a separate folder.
    5. Saves window labels and main class labels in a .npz file.

    Parameters
    ----------
    input_dir : Path
        The directory containing the input .csv files.
    output_dir : Path
        The directory where the output .npy files will be saved.
    window_size : float
        The size of the window for segmenting the signal (in seconds).
    step_size : float
        The step size for moving the window (in seconds).
    window_size_minimal : float
        The size of the window to calculate cwt over (in seconds).
    step_size_minimal : float
        The step size for the window when calculating cwt (in seconds).
    label_position : str
        The position of the label within the window ('mid', 'start', 'end').

    Returns
    -------
    None
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    sample_counter = 0
    for label_folder in sorted(input_dir.iterdir()):
        class_label = label_folder.name
        for file in sorted(label_folder.glob("*.csv")):
            df = pd.read_csv(file)
            A_x, labels = df["A_x"].values, df["label"].values

            sample_folder = output_dir / f"sample_{sample_counter}"
            sample_folder.mkdir(parents=True, exist_ok=True)

            window_labels = []
            for idx, (segment, window_label) in enumerate(window_generator(A_x, labels, window_size, step_size, label_position)):
                S = calculate_minimal_scalogram(segment, window_size_minimal, step_size_minimal)
                S = normalise_scalogram(S)

                np.save(sample_folder / f"{idx:03d}.npy", S)
                window_labels.append(window_label)

            np.savez(
                sample_folder / "labels.npz",
                labels=np.array(window_labels),
                main_class=cfg.LABEL_MAP[class_label],
            )
            sample_counter += 1
            break

        print(f"Processed label: {class_label}, total samples: {sample_counter}")
    print("Evaluation spectrogram generation completed.")


if __name__ == "__main__":
    splits = ['train', 'val', 'test']

    input_dir = cfg.DATA_DIR / "processed" / "time_domain"
    output_dir = cfg.DATA_DIR / "processed" / "minimal_scalograms"

    for split in splits:
        current_input_dir = input_dir / split
        current_output_dir = output_dir / split
        generate_training_scalograms(current_input_dir, current_output_dir, window_size=cfg.WINDOW_SIZE, step_size=cfg.STEP_SIZE, window_size_minimal=cfg.FFT_WINDOW_SIZE, step_size_minimal=cfg.FFT_STEP_SIZE, label_position=cfg.LABEL_POSITION)

    test_input_dir = input_dir / "test"
    test_output_dir = output_dir / "test_sample_level"
    generate_evaluation_scalograms(test_input_dir, test_output_dir, window_size=cfg.WINDOW_SIZE, step_size=cfg.STEP_SIZE, window_size_minimal=cfg.FFT_WINDOW_SIZE, step_size_minimal=cfg.FFT_STEP_SIZE, label_position=cfg.LABEL_POSITION)