import os 
import random
import shutil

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


def split_dataset(source_dir, train_dir, val_dir, test_dir, train_ratio=0.6, val_ratio=0.2):
    """
    Splits the dataset into training, validation, and test sets.

    Parameters:
    ----------
    source_dir : str
        Directory containing the original dataset.
    train_dir : str
        Directory to save the training set.
    val_dir : str
        Directory to save the validation set.
    test_dir : str
        Directory to save the test set.
    train_ratio : float
        Proportion of data to use for training (default is 0.6).
    val_ratio : float
        Proportion of data to use for validation (default is 0.2).

    """
    os.makedirs(train_dir, exist_ok=True)
    os.makedirs(val_dir, exist_ok=True)
    os.makedirs(test_dir, exist_ok=True)

    all_files = []
    for root, _, files in os.walk(source_dir):
        for file in files:
            all_files.append(os.path.join(root, file))

    random.shuffle(all_files)

    total_files = len(all_files)
    train_end = int(total_files * train_ratio)
    val_end = int(total_files * (train_ratio + val_ratio))

    train_files = all_files[:train_end]
    val_files = all_files[train_end:val_end]
    test_files = all_files[val_end:]

    for file in train_files:
        shutil.copy(file, os.path.join(train_dir, os.path.basename(file)))
    
    for file in val_files:
        shutil.copy(file, os.path.join(val_dir, os.path.basename(file)))
    
    for file in test_files:
        shutil.copy(file, os.path.join(test_dir, os.path.basename(file)))


if __name__ == "__main__":
    source_directory = cfg.INTERIM_DIR / 'vibration' / 'labelled'
    train_directory = cfg.PROCESSED_DATA_DIR / 'time_domain' / 'train'
    val_directory = cfg.PROCESSED_DATA_DIR / 'time_domain' / 'val'
    test_directory = cfg.PROCESSED_DATA_DIR / 'time_domain' / 'test'

    labels = os.listdir(source_directory)

    for label in labels:
        source_dir = os.path.join(source_directory, label)
        train_dir = os.path.join(train_directory, label)
        val_dir = os.path.join(val_directory, label)
        test_dir = os.path.join(test_directory, label)

        split_dataset(source_dir, train_dir, val_dir, test_dir, train_ratio=cfg.TRAIN_RATIO, val_ratio=cfg.VAL_RATIO)

        print(f"Split dataset for label '{label}' into train, val, and test sets.")
