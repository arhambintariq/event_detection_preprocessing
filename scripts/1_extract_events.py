import os 
import json
import pandas as pd
from pathlib import Path

import soxr
from scipy.signal import butter, filtfilt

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
from utils import create_export_dirs, low_pass_filter


def read_csv_timeseries(filepath: Path):
    """
    Read a CSV file into a pandas DataFrame.

    Parameters
    ----------
    filepath : Path
        The path to the CSV file.

    Returns
    -------
    pd.DataFrame
        The DataFrame containing the time series data.
    """
    try:
        df_timeseries = pd.read_csv(filepath)
    
    except FileNotFoundError as e:
        raise FileNotFoundError(f"File not found: {filepath}") from e

    return df_timeseries


def extract_events(df_timeseries: pd.DataFrame, label_task: dict, output_dir: Path, counter: dict):
    """
    Extract and process labelled vibration events from a time series DataFrame.

    This function:
    1. Extracts vibration data segments corresponding to the labelled RPM events
    2. Resamples the signal to the target sampling rate
    3. Applies a low-pass filter
    4. Exports each processed event as a CSV file organised by label.

    Parameters
    ----------
    df_timeseries : pd.DataFrame
        The DataFrame containing the time series data.
    label_task : dict
        The label task information containing start and end indices and the label.
    output_dir : Path
        The output directory where the processed events will be saved.
    counter : dict
        A counter to keep track of the number of events processed for each label.

    Returns
    -------
    None
    """

    for task_i in label_task:
        start_idx = task_i['start']
        end_idx = task_i['end']
        label = task_i['timeserieslabels'][0]

        start_time = start_idx / cfg.RPM_SR
        end_time = end_idx / cfg.RPM_SR

        start_idx_vibration = int(start_time * cfg.VIBRATION_SR)
        end_idx_vibration = int(end_time * cfg.VIBRATION_SR)

        A_x = df_timeseries.iloc[start_idx_vibration:end_idx_vibration, :]['bearingA_x'].values
        A_y = df_timeseries.iloc[start_idx_vibration:end_idx_vibration, :]['bearingA_y'].values
        B_x = df_timeseries.iloc[start_idx_vibration:end_idx_vibration, :]['bearingB_x'].values
        B_y = df_timeseries.iloc[start_idx_vibration:end_idx_vibration, :]['bearingB_y'].values

        A_x = soxr.resample(A_x, cfg.VIBRATION_SR, cfg.TARGET_SR, quality='VHQ')
        A_y = soxr.resample(A_y, cfg.VIBRATION_SR, cfg.TARGET_SR, quality='VHQ')
        B_x = soxr.resample(B_x, cfg.VIBRATION_SR, cfg.TARGET_SR, quality='VHQ')
        B_y = soxr.resample(B_y, cfg.VIBRATION_SR, cfg.TARGET_SR, quality='VHQ')

        A_x = low_pass_filter(A_x, cutoff=cfg.CUTOFF_FREQ, fs=cfg.TARGET_SR)
        A_y = low_pass_filter(A_y, cutoff=cfg.CUTOFF_FREQ, fs=cfg.TARGET_SR)
        B_x = low_pass_filter(B_x, cutoff=cfg.CUTOFF_FREQ, fs=cfg.TARGET_SR)
        B_y = low_pass_filter(B_y, cutoff=cfg.CUTOFF_FREQ, fs=cfg.TARGET_SR)

        vibration_df = pd.DataFrame({
            'A_x': A_x,
            'A_y': A_y,
            'B_x': B_x,
            'B_y': B_y
        })

        idx = counter[label]
        vibration_df.to_csv(f'{output_dir}/{label}/{idx}.csv', index=False)
        counter[label] += 1


def main(label_file: str, output_dir: Path):
    """
    Main entry point for extracting and exporting labelled vibration events.

    This function:
    1. Creates label-specific output directories.
    2. Loads the JSON file containing labelling information.
    3. Iterates over labelling tasks, loads corresponding vibration data
       and extracts events.
    4. Saves each extracted event to a CSV file.

    Parameters
    ----------
    label_file : str
        The path to the JSON file containing labelling information.
    output_dir : Path
        The directory where the extracted events will be saved.

    Returns
    -------
    None
    """

    create_export_dirs(output_dir)

    counter = {str(k): 0 for k in cfg.LABELS_DICT.keys()}

    label_file_path = cfg.LABEL_EXPORT_DIR / label_file

    if not label_file_path.exists():
        raise FileNotFoundError(f"label file: {label_file} does not exist")
    
    with open(label_file_path, 'r') as json_file:
        label_data = json.load(json_file)
        print(f'Extracting events using {label_file}')
    
    for i, task_i in enumerate(label_data):
        file_url_task_i = task_i['timeseriesUrl']
        filename_timeseries_i = file_url_task_i.split('/')[-1]
        filename_timeseries_i = filename_timeseries_i.replace('rpm', 'vibration')
        filepath_timeseries_i = cfg.RAW_DIR / 'vibration' / filename_timeseries_i
        
        print(f'Loading interim data: {filepath_timeseries_i}')
        
        df_timeseries_i = read_csv_timeseries(filepath_timeseries_i)
        print(f'Interim data shape: {df_timeseries_i.shape}')

        label_task_i = task_i['label']

        extract_events(df_timeseries_i, label_task_i, output_dir, counter)

        print(f'Completed file {i + 1}/{len(label_data)}: {file_url_task_i}')
        
        

if __name__ == "__main__":
    label_file = 'annotations.json'
    output_dir = cfg.RAW_EVENTS_DIR / 'vibration'
    main(label_file, output_dir)