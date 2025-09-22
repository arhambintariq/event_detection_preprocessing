# Event Detection Labelling

- [1. Repository Structure](#1-repository-structure)
- [2. Setup](#2-setup)
  - [2.1. Running the Docker Containers](#21-running-the-docker-containers)
- [3. Label Studio Setup](#3-label-studio-setup)
  - [3.1. Label Studio labelling configuration](#31-label-studio-labelling-configuration)
- [4. Running the Pre-processing Pipeline](#4-running-the-pre-processing-pipeline)
  - [4.1. Fetching data from remote ftp server](#41-fetching-data-from-remote-ftp-server)
  - [4.2. Labelling the Data](#42-labelling-the-data)
  - [4.3. Running the pre-processing pipeline](#43-running-the-pre-processing-pipeline)

----------------------------------------------------------------------------------------------------------------------------

## 1. Repository Structure

A brief explanation of the content of the repository.

```bash
EVENT_DETECTION_LABELLING/
├── data/                           # Directory for datasets
│   ├── interim/                    # Contains intermediate data files
│   ├── label/                      # Contains the annotations in JSON format
│   ├── label_studio/               # Contains Label Studio project files
│   ├── processed/                  # Contains processed data files (train, val, test)
│   ├── raw/                        # Contains raw data files
│   └── raw_events/                 # Contains raw extracted event data files
│
├── scripts/                        # Scripts for labelling and pre-processing data
│   ├── 1_extract_events.py         # Script to extract events from raw data
│   ├── 2_normalise_event_lengths.py# Normalises event lengths between a defined range
│   ├── 3_generate_samples.py       # Creates samples from event data (time series with noise & event)
│   ├── 4_split_data.py             # Splits data into train/validation/test sets
│   ├── 5_augment_data.py           # Script to apply data augmentation
│   ├── 6_generate_spectrograms.py  # Generates full spectrograms
│   ├── 7_generate_minimal_spectrograms.py # Generates minimal spectrograms
│   └── 8_generate_minimal_scalograms.py   # Generates minimal scalograms
│
├── src/                            # Source code for labelling and utilities
│   ├── config.py                   # Configuration file for paths/constants
│   └── utils.py                    # Helper functions shared across scripts
│
├── .gitignore                      # Specifies files to ignore in Git
├── docker-compose.yml              # Docker Compose file for container orchestration
├── Dockerfile                      # Docker configuration to build project image
├── Makefile                        # Automation of running containers
├── README.md                       # Project documentation
└── requirements.txt                # Python dependencies

```

----------------------------------------------------------------------------------------------------------------------------

## 2. Setup

### 2.1. Running the Docker Containers

To make the code reproducible, we have provided 2 docker containers, one to start label studio and the other with python requirements to run the complete pre-processing pipeline.

To start the containers use either the docker command:

```bash
docker compose up -d event_detection_label_studio
```

```bash
docker compose up -d event_detection_labelling_container
```

or to make the process simpler, use the make commands implemented in the make file:

```bash
make run_label_studio
```

```bash
make run_labelling_container
```

Once the Label Studio container is up and running, you can access Label Studio at `http://localhost:8080`.

To access the labelling container, simply attach VS Code to the running container, and the files will be available for processing.

To stop the containers use:

either:

```bash
docker compose down
```

or

```bash
make stop_container
```

----------------------------------------------------------------------------------------------------------------------------

## 3. Label Studio Setup

### 3.1. Label Studio labelling configuration

Here is the pre-defined configuration used to label the data for the event detection task:

```yaml
<View>
    <!-- Control tag for region labels -->
    <TimeSeriesLabels name="label" toName="ts">       
        <Label value="A" background="#FFA39E"/>
        <Label value="B" background="#FFC069"/>
        <Label value="C" background="#D3F261"/>
        <Label value="D" background="#5CDBD3"/>
      	<Label value="E" background="#B37FEB"/>
    </TimeSeriesLabels>

    <!-- Object tag for time series data source -->
    <TimeSeries name="ts" valueType="url" value="$timeseriesUrl" sep="," timeColumn="time" overviewChannels="rpm">
        <Channel column="rpm" units="rpm" displayFormat=",.1f" strokeColor="#1f77b4" legend="RPM"/>
        <!-- Channel column="A_x" units="g" displayFormat=",.1f" strokeColor="#ff7f0e" legend="A_x"/ -->
        <!-- Channel column="A_y" units="g" displayFormat=",.1f" strokeColor="#5CDBD3" legend="A_y"/ -->
        <!-- Channel column="B_x" units="g" displayFormat=",.1f" strokeColor="#389E0D" legend="B_x"/ -->
      	<!-- Channel column="B_y" units="g" displayFormat=",.1f" strokeColor="#9E3DFF" legend="B_y"/ -->
    </TimeSeries>
</View>
```

----------------------------------------------------------------------------------------------------------------------------

## 4. Running the Pre-processing Pipeline

### 4.1. Fetching data from remote ftp server

To begin, pull the data from the remote FTP server. You need to set the credentials on the local machine first:

```bash
dvc remote modify --local sftp_server user <user>
dvc remote modify --local sftp_server password <password>
```

Then pull the data from the remote server:

```bash
dvc pull
```

The following data is then available:

- raw/rpm:
  7 csv files
  unlabelled data
  data sampled at 9.09 Hz
  2 columns: time + rpm

- raw/vibration:
  7 csv files
  unlabelled data
  data sampled at 25.6 kHz
  4 columns: bearingA_x, bearingA_y, bearingB_x, bearingB_y

- label/annotations:
  json file containing start and end points of events and the corresponding labels based on rpm data

### 4.2. Labelling the Data

To label the data using the pre-defined configuration in Label Studio, follow these steps:

1. Start the Label Studio container (if not already running, see [2.1. Running the Docker Containers](#21-running-the-docker-containers)).
2. Access Label Studio at `http://localhost:8080`.
3. Create a new project and mount the directory `data/raw/rpm`.
4. Annotate the data.
5. Export the JSON file containing the annotations for further processing.

A JSON file with the annotations is provided: `data/label/annotations.json`, which can be used to run the pre-processing pipeline, if one does not wish to annotate the whole dataset.

### 4.3. Running the pre-processing pipeline

1. Run `1_extract_events.py`

     Reads the `annotations.json` file and the csv files in `raw/vibration`. Extracts events from the raw time series data using the annotations (5 patterns). Downsamples the events (time series) using soxr.downsample to avoid aliasing. Applies low pass filter to the downsampled data and stores the events in directories corresponding to the labels, i.e. A,B,C,D,E in the directory `data/raw_events/`.

    **config.py variables:**
    - RPM_SR = 9.09 (sampling rate for rpm data, used for labelling data)
    - VIBRATION_SR = 25600 (sampling rate for vibration data)
    - TARGET_SR = 12800 (sampling rate the data should be downsampled to)
    - CUTOFF_FREQ = 5800 (cutoff frequency for the low pass filter)

    **input:**
    - data/raw/vibration: csv files containing time series data sampled at 25.6 kHz. Each time series is 300 seconds long.
    - data/label/annotations.json: json file containing start and end points of events and the corresponding labels.
  
    **ouput:**
    - data/raw_events/vibration: csv files of events (5 different patterns), each sampled at 12.8 kHz (TARGET_FREQ) in the range of 3-20 seconds.

2. Run `2_normalise_event_lengths.py`

    Standardises event lengths using time stretching.

    **config.py variables:**
    - MIN_LEN = 8 (in seconds)
    - MAX_LEN = 12 (in seconds)

    **input:**
    - data/raw_events/vibration: csv files containing events in range 3-20 seconds
  
    **ouput:**
    - data/interim/vibration/events: csv files of events sorted according to labels. The length of each event is within the range MIN_LEN and MAX_LEN.

3. Run `3_generate_samples.py`

    Generates complete time series. Takes the events, pads noise to the left and right in order to create a fixed-length input for the model.
    A label is also assigned to each point, i.e. event (0-4) or noise (5).

    **config.py variables:**
    - EVENT_START = 15 (in seconds)
    - SAMPLE_DURATION = 45 (in seconds)

    **input:**
    - data/raw_events/vibration: csv files containing events in range 3-20 seconds
  
    **ouput:**
    - data/interim/vibration/events: csv files of events sorted according to labels. The length of each event is within the range MIN_LEN and MAX_LEN.

4. Run `4_split_data.py`

    Splits the data into train, val and test sets.

    **config.py variables:**
    - TRAIN_RATIO = 0.6
    - VAL_RATIO = 0.2

    **input:**
    - data/interim/vibration/labelled: csv files containing labelled time series samples. 5 classes with each containing samples which are 45 seconds long, sampled at 12.8 kHz.
  
    **ouput:**
    - data/processed/time_domain/train: 5 classes
    - data/processed/time_domain/val: 5 classes
    - data/processed/time_domain/test: 5 classes

5. (Optional) Run `5_augment_data.py`

    Applies data augmentation techniques to the training data. This can generate further samples and improves generalisation of the model.

    **config.py variables:**
    - AUGMENTATION_PERCENTAGE = 0.2: percentage of samples to augment
    - NOISE_LEVEL = 0.0050: amount of noise to add to the samples
    - POSITIONS = 1: number of positions time warping should be applied to
    - MAX_SPEED = 1.05: maximum speed change for time warping

    **input:**
    - data/processed/time_domain/train: 5 classes
  
    **ouput:**
    - data/processed/time_domain/augmented/noise: 5 classes
    - data/processed/time_domain/augmented/time_warp: 5 classes

6. Run `generate_spectrograms.py`

   The script takes a window of pre-defined size and slides it over the time series sample to generate spectrograms. The spectrograms are generated for each split, i.e. train, val and test and store and .npy files in the folder `data/processed/spectrograms/`. Since the model should be able to not only classify the event but also detect noise, another class, noise, is added to the dataset with the label 'X' or '5'. The script generates two types of test sets: one set 'test ' contains only uncorrelated "windows" to test window level accuracy. The other set: "test_sample_level" contains windows belonging to a single sample in one folder. This set is used to calculate sample level accuracy. The spectrograms are stored as numpy arrays and a .npz file is created for each sample which contains the label for each window and also the label for the whole sample (i.e. which event is present in the sample).

    **config.py variables:**
    - WINDOW_SIZE = 12.0 (in seconds): size of the window to slide over the time series
    - STEP_SIZE = 0.5 (in seconds): step size, i.e. the shift
    - LABEL_POSITION = 'mid': the position could be 'start', 'mid' or 'end'. This defines which position is used to determine the label of the window.

    spectrogram parameters:
    - NPERSEG = 256:    length of each FFT window
    - OVERLAP = 128:    number of points to overlap between segments
    - N_FFT = 256:      number of FFT points
  
    **input:**
    - data/processed/time_domain/train: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/val: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/test: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/augmented/noise: 5 classes (optional) (45 seconds long 1-D time series)
    - data/processed/time_domain/augmented/time_warp: 5 classes (optional) (45 seconds long 1-D time series)

    **ouput:**
    - data/processed/spectrograms/train: 5 event classes + noise class (uncorrelated windows)
    - data/processed/spectrograms/val: 5 event classes + noise class (uncorrelated windows)
    - data/processed/spectrograms/test: 5 event classes + noise class (uncorrelated windows)
    - data/processed/spectrograms/test_sample_level: no. of directories = no. of samples, each directory contains windows belonging to that sample only (correlated windows).

    The output folder contains 6 classes (5 events + noise) for train, val and test sets.
    The .npy files contain 2 dimensional arrays of shape 129 x 1,199 (frequency bins x time frames). The shape of the x-axis (time frames) is determined using the formula:

    1 + ((N - NPERSEG) / (OVERLAP)) = 1 + ((153,600 - 256) / 128) = 1,199

    where N is the number of samples in the window (12 seconds * 12,800 Hz = 153,600 samples).

7. Run `6_generate_minimal_spectrograms.py`
    Generates minimal spectrograms by reducing the number of frequency bins and adjusting the window and step size for the FFT. The script generates spectorgrams with reduced dimensionality and stores them in the same way as the previous script.

    **config.py variables:**
    - WINDOW_SIZE = 12.0 (in seconds): size of the window to slide over the time series
    - STEP_SIZE = 0.5 (in seconds): step size, i.e.
    - LABEL_POSITION = 'mid': the position could be 'start', 'mid' or 'end'. This defines which position is used to determine the label of the window.

    minimal spectrogram parameters:
    - FFT_WINDOW_SIZE = 0.05 (in seconds): window size for the FFT (50 ms instead of 20 ms)
    - FFT_STEP_SIZE = 0.03 (in seconds): step size for the FFT (30 ms instead of 10 ms)
    - FREQ_BUCKETS = 64: number of frequency buckets to reduce the spectrogram to (64 instead of 129)

    **input:**
    - data/processed/time_domain/train: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/val: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/test: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/augmented/noise: 5 classes (optional) (45 seconds long 1-D time series)
    - data/processed/time_domain/augmented/time_warp: 5 classes (optional) (45 seconds long 1-D time series)

    **ouput:**
    - data/processed/minimal_spectrograms/train: 5 event classes + noise class (uncorrelated windows)
    - data/processed/minimal_spectrograms/val: 5 event classes + noise class (uncorrelated windows)
    - data/processed/minimal_spectrograms/test: 5 event classes + noise class (uncorrelated windows)
    - data/processed/minimal_spectrograms/test_sample_level: no. of directories = no. of samples, each directory contains windows belonging to that sample only (correlated windows).

    dimension of the output (minimal) spectrograms: 64 x 399 (frequency bins x time frames)

    Formula to determine the shape of the x-axis (time frames):
    (N - window_length) / (step_size) + 1 = (153,600 - 640) / 384 + 1 = 399

    where N is the number of samples in the window (12 seconds * 12,800 Hz = 153,600 samples) and window length = 0.05 * 12,800 = 640 samples and step_size = 0.03 * 12,800 = 384 samples.

8. Run `7_generate_minimal_scalograms.py`

    Generates minimal scalograms using Continuous Wavelet Transform (CWT). The script generates scalograms with reduced dimensionality and stores them in the same way as the spectrograms and minimal spectrograms.
    The scales used are defined in the script `7_generate_minimal_scalograms.py` as:
    SCALES = np.arange(1, 128, 2)
    This results in 64 scales, which is similar to the number of frequency buckets used in the minimal spectrograms. The resolution can be adjusted by changing the step size in the np.arange function.

    **config.py variables:**
    FFT_WINDOW_SIZE = 0.05 (in seconds): window size for the CWT (50 ms instead of 20 ms)
    FFT_STEP_SIZE = 0.03 (in seconds): step size for the CWT (30 ms instead of 10 ms)

    The CWT does not calculate the FFT! The parameters above are defined for minimal spectrograms, but are used here aswell for consistency.

    **input:**
    - data/processed/time_domain/train: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/val: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/test: 5 classes (45 seconds long 1-D time series)
    - data/processed/time_domain/augmented/noise: 5 classes (optional) (45 seconds long 1-D time series)
    - data/processed/time_domain/augmented/time_warp: 5 classes (optional) (45 seconds long 1-D time series)

    **ouput:**
    - data/processed/minimal_scalograms/train: 5 event classes + noise class (uncorrelated windows)
    - data/processed/minimal_scalograms/val: 5 event classes + noise class (uncorrelated windows)
    - data/processed/minimal_scalograms/test: 5 event classes + noise class (uncorrelated windows)
    - data/processed/minimal_scalograms/test_sample_level: no. of directories = no. of samples, each directory contains windows belonging to that sample only (correlated windows).
  
    Dimension of the output (minimal) scalograms: 64 x 399 (scales x time frames)

----------------------------------------------------------------------------------------------------------------------------
