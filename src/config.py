from pathlib import Path


class MainConfig():
    """Main Configuration Class"""

    PROJECT_DIR = Path(__file__).resolve().parents[1]
    DATA_DIR = PROJECT_DIR / 'data'
    RAW_DIR = DATA_DIR / 'raw'
    RAW_EVENTS_DIR = DATA_DIR / 'raw_events'
    INTERIM_DIR = DATA_DIR / 'interim'
    PROCESSED_DATA_DIR = DATA_DIR / 'processed'

    LABEL_EXPORT_DIR = DATA_DIR / 'label'

    DEFAULT_LABEL = 5
    LABELS_DICT = {"A": 0,
                   "B": 1,
                   "C": 2,
                   "D": 3,
                   "E": 4}

    LABEL_MAP = {"A": 0,
                 "B": 1,
                 "C": 2,
                 "D": 3,
                 "E": 4,
                 "X": 5}

    # settings 1_extract_events.py
    # sampling rate in Hz
    RPM_SR = 9.09
    VIBRATION_SR = 25600
    TARGET_SR = 12800

    CUTOFF_FREQ = 5800

    # settings 2_normalise_event_lengths.py
    MIN_LEN = 8   # in seconds
    MAX_LEN = 12

    # settings 3_generate_samples.py
    SAMPLE_DURATION = 45
    EVENT_START = 15
    FADE_LEN = 10

    # settings 4_split_data.py
    TRAIN_RATIO = 0.6
    VAL_RATIO = 0.2
    
    # window generation settings
    WINDOW_SIZE = 12.0 # in seconds
    STEP_SIZE = 0.5 # in seconds
    LABEL_POSITION = 'mid'  # 'start', 'mid', 'end'

    # settings 6_generate_spectrograms.py
    NPERSEG = 256   # length of each FFT window
    OVERLAP = 128   # number of points to overlap between segments
    N_FFT = 256     # number of FFT points

    # settings 7_generate_minimal_spectrograms.py
    FFT_WINDOW_SIZE = 0.05 # in seconds
    FFT_STEP_SIZE = 0.03 # in seconds
    FREQ_BUCKETS = 64

