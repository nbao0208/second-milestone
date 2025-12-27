# Introduction to Data Science - Course Milestone 2

# LaTeX Hierarchical Parsing and Reference Matching Pipeline

## Project Overview
This project implements a complete data science pipeline to transform unstructured raw LaTeX data into structured hierarchical formats and perform citation matching using machine learning.

The workflow addresses two main objectives:
1.  **Hierarchical Parsing & Standardization**: parsing raw LaTeX source files (including multi-file projects) into a hierarchical JSON tree structure, deduplicating content, and standardizing mathematical/textual elements.
2.  **Reference Matching Pipeline**: A supervised learning system that matches extracted BibTeX entries to arXiv metadata using feature engineering and ranking algorithms, evaluated using Mean Reciprocal Rank (MRR).

## Project Structure
The repository is organized as follows:

```text
.
├── data/                   # Data storage
│   ├── dataset/            # Ground truth and reference datasets
│   ├── raw/                # Raw LaTeX source files
│   ├── processed/          # Intermediate processed files
│   └── output/             # Final JSON outputs and predictions
├── src/
│   ├── matching/           # Module for Reference Matching (Section 2.2)
│   │   ├── features.py     # Feature engineering logic
│   │   ├── labeler.py      # Logic for creating ground truth labels
│   │   ├── model.py        # ML model definition and training
│   │   └── preprocess.py   # Text cleaning for matching task
│   ├── parser/             # Module for LaTeX Parsing (Section 2.1)
│   │   ├── cleaner.py      # Regex-based cleaning and normalization
│   │   └── tex_parser.py   # Core logic for hierarchy construction
│   ├── notebooks/          # Jupyter Notebooks for experiments & execution
│   │   ├── clean_invalid.ipynb    # Step 1: Data filtering and valid source detection
│   │   ├── parser_experiment.ipynb # Step 2: Hierarchy construction execution
│   │    └── model_experiment.ipynb  # Step 3: ML pipeline training and evaluation
│   └── utils/              # Utility scripts
│       ├── config.py       # Configuration constants
│       ├── file_util.py    # File I/O helpers
│       └── metrics.py      # Evaluation metrics (MRR)
├── requirements.txt        # Python dependencies
└── README.md               # Project documentation

```

## Installation & Setup

1. **Prerequisites**
* Python 3.8+
* Jupyter Notebook


2. **Environment Setup**
It is recommended to use a virtual environment.
```bash
# Create virtual environment
python -m venv venv

# Activate environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

```


3. **Install Dependencies**
```bash
pip install -r requirements.txt

```



## Usage & Execution Flow

The project execution is divided into two phases, controlled via the notebooks in `src/notebooks/`.

### Phase 1: Hierarchical Parsing

To parse the raw LaTeX files into the required JSON structure:

1. Open **`src/notebooks/clean_invalid.ipynb`**
2. Run the cells sequentially
3. Open **`src/notebooks/parser_experiment.ipynb`**.
4. Run the cells sequentially.
5. **Process:**

* The notebook utilizes `src/parser/tex_parser.py` to filter all the valid latex sources that have main.tex file and identify the main compilation path and build the document tree.
* It calls `src/parser/cleaner.py` to normalize math environments and remove formatting commands.


4. **Output:**

* Generates structured `<yymm-id>.json` files in the `data/processed/` directory containing the `elements` and `hierarchy` keys.



### Phase 2: Reference Matching

To train the model and match BibTeX entries to arXiv IDs:

1. Open **`src/notebooks/model_experiment.ipynb`**.
2. Run the cells sequentially.
3. **Process:**
* **Preprocessing:** Uses `src/matching/preprocess.py` to clean text.
* **Labeling:** Uses `src/matching/labeler.py` to generate the training pairs (manual + automatic).
* **Feature Engineering:** Uses `src/matching/features.py` to calculate similarity scores and other features.
* **Modeling:** Trains the model defined in `src/matching/model.py`.


4. **Evaluation:**
* Calculates the Mean Reciprocal Rank (MRR) on the test set using `src/utils/metrics.py`.


5. **Output:**
* Generates `pred.json` containing `groundtruth` and ranked `prediction` lists.


## Authors

* **Student ID:** 23127156 and 23127242
* **Course:** Introduction to Data Science
* **University:** University of Science, VNU-HCMC
