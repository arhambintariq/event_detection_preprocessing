import os
import numpy as np
import pandas as pd
from scipy.signal import spectrogram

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

LABEL_MAP_REVERSED = {v: k for k, v in cfg.LABEL_MAP.items()}


def compute_spectrogram(segment, nperseg=256, overlap=128, nfft=256):
    """
    Compute a normalised log-scaled spectrogram for a signal segment.

    Parameters
    ----------
    segment : np.ndarray
        The input signal segment.
    nperseg : int
        Length of each FFT window. Default is 256.
    overlap : int
        Number of points to overlap between segments. Default is 128.
    nfft : int
        Number of fft points. Default is 256.

    Returns
    -------
    np.ndarray
        The normalised log-scaled spectrogram.
    """
    
    t, f, S = spectrogram(segment, fs=cfg.TARGET_SR, nperseg=nperseg, noverlap=overlap, nfft=nfft)
    S = 10 * np.log10(S + 1e-10)
    return (S - S.min()) / (S.max() - S.min())


def generate_training_spectrograms(input_dir, output_dir, window_size=15.0, step_size=0.5, label_position="mid", nfft=256, overlap=128, nperseg=256):
    """
    Generate spectrograms for training from labelled vibration signals.

    Function:
    1. iterates through labelled csv files in input directory
    2. extracts sliding windows from the vibration signals
    3. computes normalised spectrograms for each window
    4. Saves them as '.npy' files organised by class labels

    Parameters
    ----------
    input_dir : Path
        The input directory containing the labelled CSV files.
    output_dir : Path
        The output directory where the spectrograms will be saved.
    window_size : float
        The size of the sliding window in seconds.
    step_size : float
        The step size for the sliding window in seconds.
    label_position : str
        The position of the label to use for each window ('mid', 'start', 'end').
    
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
                S = compute_spectrogram(segment, nperseg=nperseg, overlap=overlap, nfft=nfft)
                saving_dir = output_dir / LABEL_MAP_REVERSED[int(window_label)]
                idx = counter[LABEL_MAP_REVERSED[int(window_label)]]
                np.save(saving_dir / f"{idx}.npy", S)
                counter[LABEL_MAP_REVERSED[int(window_label)]] += 1

        print(f"Completed processing label: {label}")
    print("Training spectrogram generation completed.")


def generate_evaluation_spectrograms(input_dir, output_dir, window_size, step_size, label_position="mid", nfft=256, overlap=128, nperseg=256):
    """
    Generate spectrograms for evaluation with sample-wise organisation i.e. spectrograms
    from a single sample are stored together.

    Function:
    1. iterates through labelled csv files in input directory
    2. splits each file into sliding windows and computes spectrograms
    3. saves spectrograms for each file into a separate sample folder (.npy files)
    4. saves the associated window labels and main class labels in a .npz file

    Parameters
    ----------
    input_dir : Path
        The input directory containing the labelled CSV files.
    output_dir : Path
        The output directory where the evaluation spectrograms will be saved.
    window_size : float
        The size of the sliding window in seconds.
    step_size : float
        The step size for the sliding window in seconds.
    label_position : str
        The position of the label to use for each window ('mid', 'start', 'end').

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
                S = compute_spectrogram(segment, nperseg=nperseg, overlap=overlap, nfft=nfft)
                np.save(sample_folder / f"{idx:03d}.npy", S)
                window_labels.append(window_label)

            np.savez(sample_folder / "labels.npz", labels=np.array(window_labels), main_class=cfg.LABEL_MAP[class_label])
            sample_counter += 1

        print(f"Processed label: {class_label}, total samples: {sample_counter}")
    print("Evaluation spectrogram generation completed.")


if __name__ == "__main__":
    splits = ['train', 'val', 'test']

    input_dir = cfg.DATA_DIR / "processed" / "time_domain"
    output_dir = cfg.DATA_DIR / "processed" / "spectrograms"

    for split in splits:
        current_input_dir = input_dir / split
        current_output_dir = output_dir / split
        generate_training_spectrograms(current_input_dir, current_output_dir, window_size=cfg.WINDOW_SIZE, step_size=cfg.STEP_SIZE, label_position=cfg.LABEL_POSITION, nfft=cfg.N_FFT, overlap=cfg.OVERLAP, nperseg=cfg.NPERSEG)

    test_input_dir = input_dir / "test"
    test_output_dir = output_dir / "test_sample_level"
    generate_evaluation_spectrograms(test_input_dir, test_output_dir, window_size=cfg.WINDOW_SIZE, step_size=cfg.STEP_SIZE, label_position=cfg.LABEL_POSITION, nfft=cfg.N_FFT, overlap=cfg.OVERLAP, nperseg=cfg.NPERSEG)
