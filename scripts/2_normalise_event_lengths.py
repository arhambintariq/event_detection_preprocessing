import numpy as np
import os
import pandas as pd
import librosa
from pathlib import Path
from random import shuffle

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


def resize_event(df: pd.DataFrame, factor: float):
    """
    Resize the vibration event by time-stretching.

    This function applies librosa's time_stretch to each vibration channel to
    match a target duration. The idea is to keep the length of each event within
    a certain range.

    Parameters
    ----------
    df : pd.DataFrame
        The input DataFrame containing vibration data.
    factor : float
        The time-stretching factor to apply to the vibration channels.
        Values > 1 -> speed up (shorten the duration)
        Values < 1 -> slow down (lengthen the duration)

    Returns
    -------
    pd.DataFrame
        The resized DataFrame with time-stretched vibration data.
    """

    A_x = df['A_x'].values
    A_y = df['A_y'].values
    B_x = df['B_x'].values
    B_y = df['B_y'].values

    resized_A_x = librosa.effects.time_stretch(A_x, rate=factor)
    resized_A_y = librosa.effects.time_stretch(A_y, rate=factor)
    resized_B_x = librosa.effects.time_stretch(B_x, rate=factor)
    resized_B_y = librosa.effects.time_stretch(B_y, rate=factor)

    resized_df = pd.DataFrame({
        'A_x': resized_A_x,
        'A_y': resized_A_y,
        'B_x': resized_B_x,
        'B_y': resized_B_y
    })

    return resized_df


def normalise_and_save(df: pd.DataFrame, output_dir: Path, counter: int, duration: float):
    """
    Normalise the events to the given duration and save them in the specified output directory.

    Parameters
    ----------
    df : pd.DataFrame
        The input DataFrame containing vibration data.
    output_dir : Path
        The directory where the resized event files will be saved.
    counter : int
        The current file counter for naming the output files.
    duration : float
        The target duration for the events.

    Returns
    -------
    int
        The updated file counter.
    """
    target_length = int(duration * cfg.TARGET_SR)
    factor = len(df['A_x']) / target_length
    resized_df = resize_event(df, factor)

    out_path = output_dir / f'{counter:02d}.csv'
    resized_df.to_csv(out_path, index=False)

    return counter + 1


def process_class(label: str, events_dir: Path, saving_dir: Path, total_samples: int = 75):
    """
    This function loads vibration event files for a given label, resizes each event
    to a random duration within the defined bounds in config file, and saves the 
    resized events to an output directory.

    The resizing is done by:
    1. Determining the target length based on sampled random duration.
    2. Calculating the time-stretch factor relative to the original length.

    Since the number of samples for each label are different, the function changes 
    the duration to balance the samples for each label.

    Parameters
    ----------
    label : str
        The label of the class to be processed (e.g., 'A', 'B').
    events_dir : Path
        The directory containing the input vibration event files.
    saving_dir : Path
        The directory where the resized event files will be saved.
    total_samples : int
        The total number of samples to generate for each class. Default is 75.

    Returns
    -------
    None
    """

    input_dir = events_dir / label
    output_dir = saving_dir / label
    output_dir.mkdir(parents=True, exist_ok=True)

    files = [input_dir / f for f in os.listdir(input_dir)]

    counter = 0

    for file in files:
        df = pd.read_csv(file)
        duration = np.random.randint(cfg.MIN_LEN, cfg.MAX_LEN + 1)
        counter = normalise_and_save(df, output_dir, counter, duration)


def main(events_dir: Path, saving_dir: Path):
    """
    Main function to process vibration event files.

    Parameters
    ----------
    events_dir : Path
        The directory containing the input vibration event files.
    saving_dir : Path
        The directory where the resized event files will be saved.

    Returns
    -------
    None
    """

    for label in ["A", "B", "C", "D", "E"]:
        input_dir = events_dir
        output_dir = saving_dir
        process_class(label, input_dir, output_dir)
        print(f'Processed label: {label}')



if __name__ == "__main__":
    input_dir = cfg.DATA_DIR / 'raw_events' / 'vibration'
    output_dir = cfg.INTERIM_DIR / 'vibration' / 'events'

    main(input_dir, output_dir)
