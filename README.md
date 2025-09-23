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
    - [1. `1_extract_events.py`](#1-1_extract_eventspy)
    - [2. `2_normalise_event_lengths.py`](#2-2_normalise_event_lengthspy)
    - [3. `3_generate_samples.py`](#3-3_generate_samplespy)
    - [4. `4_split_data.py`](#4-4_split_datapy)
    - [5. (Optional) `5_augment_data.py`](#5-optional-5_augment_datapy)
    - [6. `generate_spectrograms.py`](#6-generate_spectrogramspy)
    - [7. `6_generate_minimal_spectrograms.py`](#7-6_generate_minimal_spectrogramspy)
    - [8. `7_generate_minimal_scalograms.py`](#8-7_generate_minimal_scalogramspy)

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

---

#### 1. `1_extract_events.py`

Reads annotations and raw vibration data, extracts events, downsamples, and applies a low-pass filter. Outputs events organised by label.  

<details>
<summary><strong>Details</strong></summary>

**Config variables (from `config.py`):**

| Variable       | Value  | Description |
|----------------|--------|-------------|
| `RPM_SR`       | 9.09   | Sampling rate for RPM data (used for labelling) |
| `VIBRATION_SR` | 25600  | Sampling rate for vibration data |
| `TARGET_SR`    | 12800  | Target downsampling rate |
| `CUTOFF_FREQ`  | 5800   | Low-pass filter cutoff |

**Input:**

- `data/raw/vibration/`: CSV files (25.6 kHz, 300s each)  
- `data/label/annotations.json`: Event annotations

**Output:**

- `data/raw_events/vibration/`: Event CSVs (3–20s, 12.8 kHz)  

</details>  

---

#### 2. `2_normalise_event_lengths.py`

Standardises event lengths using time stretching.  

<details>
<summary><strong>Details</strong></summary>

**Config variables:**  

| Variable  | Value | Description |
|-----------|-------|-------------|
| `MIN_LEN` | 8     | Minimum event length (s) |
| `MAX_LEN` | 12    | Maximum event length (s) |

**Input:**

- `data/raw_events/vibration/` (3–20s events)  

**Output:**

- `data/interim/vibration/events/` (8–12s events, sorted by label)  

</details>  

---

#### 3. `3_generate_samples.py`

Generates fixed-length time series by padding events with noise. Assigns labels (0–4 = events, 5 = noise).  

<details>
<summary><strong>Details</strong></summary>

**Config variables:**  

| Variable          | Value | Description |
|-------------------|-------|-------------|
| `EVENT_START`     | 15    | Start position of event (s) |
| `SAMPLE_DURATION` | 45    | Total sample duration (s) |

**Input:**  

- `data/interim/vibration/events/` (csv files containing events in range 8-12 seconds)

**Output:**

- `data/interim/vibration/labelled/` (45s labelled samples, 12.8 kHz)  

</details>  

---

#### 4. `4_split_data.py`

Splits the data into train, validation, and test sets.  

<details>
<summary><strong>Details</strong></summary>

**Config variables:**  

| Variable      | Value | Description |
|---------------|-------|-------------|
| `TRAIN_RATIO` | 0.6   | Training split |
| `VAL_RATIO`   | 0.2   | Validation split |

**Input:**

- `data/interim/vibration/labelled/` (45s labelled samples, 5 classes, 12.8 kHz)

**Output:**

- `data/processed/time_domain/train/` (45s labelled samples, 5 classes, 12.8 kHz)  
- `data/processed/time_domain/val/` (45s labelled samples, 5 classes, 12.8 kHz)  
- `data/processed/time_domain/test/` (45s labelled samples, 5 classes, 12.8 kHz)  

</details>  

---

#### 5. (Optional) `5_augment_data.py`

Applies data augmentation (noise, time warping) to improve generalisation.

<details>
<summary><strong>Details</strong></summary>

**Config variables:**  

| Variable                | Value  | Description |
|-------------------------|--------|-------------|
| `AUGMENTATION_PERCENTAGE` | 0.2  | Percentage of samples to augment |
| `NOISE_LEVEL`           | 0.0050 | Noise magnitude |
| `POSITIONS`             | 1      | Positions for time warping |
| `MAX_SPEED`             | 1.05   | Max speed change for time warping |

**Input:**

- `data/processed/time_domain/train/`  (45s labelled samples, 5 classes, 12.8 kHz)

**Output:**

- `data/processed/time_domain/augmented/noise/` (45s labelled samples, 5 classes, 12.8 kHz)  
- `data/processed/time_domain/augmented/time_warp/` (45s labelled samples, 5 classes, 12.8 kHz)  

</details>

---

#### 6. `generate_spectrograms.py`

Generates spectrograms using a sliding window. Produces both window-level and sample-level test sets.

<details>
<summary><strong>Details</strong></summary>

**Config variables:**  

| Variable        | Value | Description |
|-----------------|-------|-------------|
| `WINDOW_SIZE`   | 12.0  | Window size (s) |
| `STEP_SIZE`     | 0.5   | Step size (s) |
| `LABEL_POSITION`| mid   | Label position (`start`, `mid`, `end`) |

**Spectrogram parameters:**  

| Parameter | Value | Description |
|-----------|-------|-------------|
| `NPERSEG` | 256   | FFT window length |
| `OVERLAP` | 128   | Overlap points |
| `N_FFT`   | 256   | FFT points |

**Input:**

- `data/processed/time_domain/{train,val,test}/` (1-D time series, 45s, 5 classes)
- `data/processed/time_domain/augmented/{noise,time_warp}/` (optional)

**Output:**

- `data/processed/spectrograms/{train,val,test}/` (5 classes + noise, uncorrelated windows, saved as .npy files)
- `data/processed/spectrograms/test_sample_level/` (per-sample directories, correlated windows, .npy files and a single .npz file per sample with labels)

**Notes:** 

- Output: 2D arrays, shape **129 × 1199** (freq bins × time frames).
- Time frames formula:  
  \[
  1 + \frac{N - NPERSEG}{OVERLAP} = 1 + \frac{153600 - 256}{128} = 1199
  \]  
  where \(N = 12s × 12,800Hz = 153,600\).

</details>  

---

#### 7. `6_generate_minimal_spectrograms.py`

Generates lower-dimensional representation of spectrograms by averaging frequency bins.  

<details>
<summary><strong>Details</strong></summary>

**Config variables:**  

| Variable        | Value | Description |
|-----------------|-------|-------------|
| `WINDOW_SIZE`   | 12.0  | Sliding window size (s) |
| `STEP_SIZE`     | 0.5   | Step size (s) |
| `LABEL_POSITION`| mid   | Label position (`start`, `mid`, `end`) |

**Minimal spectrogram parameters:**  

| Parameter         | Value  | Description |
|-------------------|--------|-------------|
| `FFT_WINDOW_SIZE` | 0.05 s | FFT window (50 ms) |
| `FFT_STEP_SIZE`   | 0.03 s | FFT step (30 ms) |
| `FREQ_BUCKETS`    | 64     | Reduced frequency bins |

**Input:**

- Same as `generate_spectrograms.py`

**Output:**

- `data/processed/minimal_spectrograms/{train,val,test}/` (5 classes + noise, uncorrelated windows, saved as .npy files)
- `data/processed/minimal_spectrograms/test_sample_level/` (per-sample directories, correlated windows, .npy files and a single .npz file per sample with labels)

**Notes:**

- Output: 2D arrays, shape **64 × 399**.  
- Time frames formula:  
  \[
  \frac{N - \text{window length}}{\text{step size}} + 1 = \frac{153600 - 640}{384} + 1 = 399
  \]  

</details>  

---

#### 8. `7_generate_minimal_scalograms.py`

Generates minimal scalograms using Continuous Wavelet Transform (CWT).  

<details>
<summary><strong>Details</strong></summary>

**Config variables:**  

| Variable         | Value  | Description |
|------------------|--------|-------------|
| `FFT_WINDOW_SIZE`| 0.05 s | Used for consistency with minimal spectrograms |
| `FFT_STEP_SIZE`  | 0.03 s | Used for consistency with minimal spectrograms |

**Input:**

- Same as `generate_spectrograms.py`

**Output:**

- `data/processed/minimal_scalograms/{train,val,test}/` (5 classes + noise, uncorrelated windows, saved as .npy files)
- `data/processed/minimal_scalograms/test_sample_level/` (per-sample directories, correlated windows, .npy files and a single .npz file per sample with labels)

**Scales:**

Scales are defined in `7_generate_minimal_scalograms.py`. The resolution can be adjusted by changing the step size in the np.arange function.

```python
SCALES = np.arange(1, 128, 2)  # 64 scales
```

**Notes:**

- Output: 2D arrays, shape **64 × 399** (scales × time frames).

----------------------------------------------------------------------------------------------------------------------------
