import numpy as np
import os
import pandas as pd
import random

from tsaug import TimeWarp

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

from src.config import MainConfig as cfg


feature_cols = ['A_x', 'A_y', 'B_x', 'B_y']


def time_warp_event(df: pd.DataFrame, positions: int, max_speed: float):
    """
    Apply time warping augmentation to vibration data.

    Time warping simulates temporal distortions by stretching or compressing
    different regions of the signal at random positions.

    Parameters
    ----------
    df : pd.DataFrame
        Input DataFrame containing vibration data.
    positions : int
        Number of positions to apply time warping where speed change should be applied
    max_speed : float
        Maximum speed ratio for time warping.

    Returns
    -------
    pd.DataFrame
        Dataframe containing the time-warped vibration data.
    """

    A_x = df['A_x'].values
    A_y = df['A_y'].values
    B_x = df['B_x'].values
    B_y = df['B_y'].values

    time_warped_A_x = TimeWarp(n_speed_change=positions, max_speed_ratio=max_speed).augment(A_x)
    time_warped_A_y = TimeWarp(n_speed_change=positions, max_speed_ratio=max_speed).augment(A_y)
    time_warped_B_x = TimeWarp(n_speed_change=positions, max_speed_ratio=max_speed).augment(B_x)
    time_warped_B_y = TimeWarp(n_speed_change=positions, max_speed_ratio=max_speed).augment(B_y)

    warped_df = pd.DataFrame({
        'A_x': time_warped_A_x,
        'A_y': time_warped_A_y,
        'B_x': time_warped_B_x,
        'B_y': time_warped_B_y
    })

    return warped_df


def add_noise(df: pd.DataFrame, noise_level: float = 0.0025) -> pd.DataFrame:
    """
    Apply additive Gaussian noise to the vibration data.

    Parameters
    ----------
    df : pd.DataFrame
        Input DataFrame containing vibration data.
    noise_level : float
        Standard deviation of the Gaussian noise to be added. Default is 0.0025.

    Returns
    -------
    pd.DataFrame
        DataFrame with Gaussian noise added to vibration data.
    """
    noise = np.random.normal(0, noise_level, df[feature_cols].shape)
    df[feature_cols] = df[feature_cols] + noise
    return df


def main(input_dir, output_dir, augmentation_percentage, noise_level, positions, max_speed):
    """
    Main function to perform data augmentation on vibration data.

    Parameters
    ----------
    input_dir : Path
        Directory containing the input vibration data.
    output_dir : Path
        Directory to save the augmented vibration data.
    augmentation_percentage : float
        Fraction of files per label to augment (0-1).
    noise_level : float
        Standard deviation of the Gaussian noise to be added.
    positions : int
        Number of positions to apply time warping.
    max_speed : float
        Maximum speed ratio for time warping.

    Returns
    -------
    None
    """

    for label in os.listdir(input_dir):
        current_label_files = os.listdir(input_dir / label)
        num_to_augment = int(len(current_label_files) * augmentation_percentage)
        to_augment = random.sample(current_label_files, num_to_augment)

        noise_dir = output_dir / 'noise' / label
        time_warped_dir = output_dir / 'time_warped' / label

        noise_dir.mkdir(parents=True, exist_ok=True)
        time_warped_dir.mkdir(parents=True, exist_ok=True)

        for i, file in enumerate(to_augment):
            file_path = input_dir / label / file
            df = pd.read_csv(file_path)

            noisy_df = add_noise(df, noise_level=noise_level)
            noisy_df.to_csv(output_dir / 'noise' / label / file, index=False)

            warped_df = time_warp_event(df, positions=positions, max_speed=max_speed)
            warped_df.to_csv(output_dir / 'time_warped' /  label / file, index=False)
        
        print(f'Augmented {num_to_augment} samples for label: {label}')
    


if __name__ == "__main__":
    input_dir = cfg.DATA_DIR / 'processed' / 'time_domain' / 'train'
    output_dir = cfg.DATA_DIR / 'processed' / 'time_domain' / 'augmented'

    augmentation_percentage = 0.2
    noise_level = 0.0050
    positions = 1
    max_speed = 1.05
    
    main(input_dir, output_dir, augmentation_percentage, noise_level, positions, max_speed)
