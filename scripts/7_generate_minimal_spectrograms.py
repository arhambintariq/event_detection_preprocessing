import os
import numpy as np
import pandas as pd
from scipy.signal import get_window
from scipy.fftpack import fft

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


def calculate_minimal_spectrogram(data, window_size, step_size, fft_bins, freq_buckets):
    """
    Computes a minimal spectrogram representation using FFT and frequency bucketing.

    This function:
    1. Splits the singal into overlapping windows.
    2. Applies a Hann window to each segment.
    3. Computes the FFT magnitude spectrum.
    4. Reduces the frequency resolution by averaging FFT bins into buckets.

    Parameters
    ----------
    data : np.ndarray
        The input signal.
    window_size : float
        Window length in seconds.
    step_size : float
        The step size between windows in seconds.
    fft_bins : int
        The number of FFT bins to compute.
    freq_buckets : int
        The number of frequency buckets to downsample into.

    Returns
    -------
    np.ndarray
        The computed 2D minimal spectrogram.
    """

    window_length = int(window_size * cfg.TARGET_SR)
    step_length = int(step_size * cfg.TARGET_SR)
    window = get_window("hann", window_length)

    spectrogram = []
    for start in range(0, len(data) - window_length, step_length):
        segment = data[start:start + window_length] * window

        fft_result = np.abs(fft(segment, n=fft_bins)[:fft_bins // 2])
        reduced_features = np.mean(
            fft_result.reshape(-1, fft_bins // (2 * freq_buckets)), axis=1
        )
        spectrogram.append(reduced_features)

    return np.array(spectrogram).T


def normalise_spectrogram(S):
    """
    Convert a spectrogram to log-scale and normalise it between 0 and 1.

    Parameters
    ----------
    S : np.ndarray
        The input spectrogram array.
    
    Returns
    -------
    np.ndarray
        The normalised spectrogram array with values in [0, 1]
    """
    S = 10 * np.log10(S + 1e-10)
    return (S - S.min()) / (S.max() - S.min())


def generate_training_spectrograms(input_dir, output_dir, window_size=12.0, step_size=0.5, window_size_fft=0.05, step_size_fft=0.03, freq_buckets=64, nfft=256, label_position="mid"):
    """
    Generate minimal spectrograms for training and save them as .npy files.

    This function:
    1. Iterates over labelled csv files containing vibration data.
    2. Extracts sliding windows from the signal.
    3. Computes reduced spectrograms via FFT bucketing.
    4. Normalises the spectrograms
    5. Saves the spectrograms into class-specific directories.

    Parameters
    ----------
    input_dir : Path
        The directory containing the input CSV files.
    output_dir : Path
        Directory where spectrogram files will be saved.
    window_size : float
        The size of the sliding window in seconds. Default is 12.0
    step_size : float
        The step size for the sliding window in seconds. Default is 0.5
    window_size_fft : float
        The size of the FFT window in seconds. Default is 0.05
    step_size_fft : float
        The step size for the FFT window in seconds. Default is 0.03
    freq_buckets : int
        The number of frequency buckets to downsample into. Default is 64
    nfft : int
        The number of FFT bins to compute. Default is 256
    label_position : str
        The position of the label taken from the window ('mid', 'start', 'end').
    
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
                S = calculate_minimal_spectrogram(segment, window_size_fft, step_size_fft, nfft, freq_buckets)
                S = normalise_spectrogram(S)

                saving_dir = output_dir / LABEL_MAP_REVERSED[int(window_label)]
                idx = counter[LABEL_MAP_REVERSED[int(window_label)]]
                np.save(saving_dir / f"{idx}.npy", S)
                counter[LABEL_MAP_REVERSED[int(window_label)]] += 1

        print(f"Completed processing label: {label}")
    print("Training spectrogram generation completed.")


def generate_evaluation_spectrograms(input_dir, output_dir, window_size=12.0, step_size=0.5, window_size_fft=0.05, step_size_fft=0.03, freq_buckets=64, nfft=256, label_position="mid"):
    """
    Generate minimal spectrograms for evaluation with per-sample organisation.

    This function:
    1. Iterates through labelled CSV files
    2. Computes spectrograms for sliding windows
    3. Saves spectrograms for each input file into a dedicated folder
    4. Saves window labels and main class label in a .npz file

    Parameters
    ----------
    input_dir : Path
        The directory containing the input CSV files.
    output_dir : Path
        Directory where evaluation spectrogram files will be saved.
    window_size : float
        The size of the sliding window in seconds. Default is 12.0.
    step_size : float
        The step size for the sliding window in seconds. Default is 0.5.
    window_size_fft : float
        The size of the FFT window in seconds. Default is 0.05.
    step_size_fft : float
        The step size for the FFT window in seconds. Default is 0.03.
    freq_buckets : int
        The number of frequency buckets to downsample into. Default is 64.
    nfft : int
        The number of FFT bins to compute. Default is 256.
    label_position : str
        The position of the label taken from the window ('mid', 'start', 'end').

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
                S = calculate_minimal_spectrogram(segment, window_size_fft, step_size_fft, nfft, freq_buckets)
                S = normalise_spectrogram(S)

                np.save(sample_folder / f"{idx:03d}.npy", S)
                window_labels.append(window_label)

            np.savez(sample_folder / "labels.npz", labels=np.array(window_labels), main_class=cfg.LABEL_MAP[class_label])
            sample_counter += 1

        print(f"Processed label: {class_label}, total samples: {sample_counter}")
    print("Evaluation spectrogram generation completed.")



if __name__ == "__main__":
    splits = ['train', 'val', 'test']

    input_dir = cfg.DATA_DIR / "processed" / "time_domain"
    output_dir = cfg.DATA_DIR / "processed" / "minimal_spectrograms"

    for split in splits:
        current_input_dir = input_dir / split
        current_output_dir = output_dir / split
        generate_training_spectrograms(current_input_dir, current_output_dir, window_size=cfg.WINDOW_SIZE, step_size=cfg.STEP_SIZE, window_size_fft=cfg.FFT_WINDOW_SIZE, step_size_fft=cfg.FFT_STEP_SIZE, freq_buckets=cfg.FREQ_BUCKETS, nfft=cfg.N_FFT, label_position=cfg.LABEL_POSITION)

    test_input_dir = input_dir / "test"
    test_output_dir = output_dir / "test_sample_level"
    generate_evaluation_spectrograms(test_input_dir, test_output_dir, window_size=cfg.WINDOW_SIZE, step_size=cfg.STEP_SIZE, window_size_fft=cfg.FFT_WINDOW_SIZE, step_size_fft=cfg.FFT_STEP_SIZE, freq_buckets=cfg.FREQ_BUCKETS, nfft=cfg.N_FFT, label_position=cfg.LABEL_POSITION)